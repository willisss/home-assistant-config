"""Supervisor-managed read-only shadow. Own data and ingress; no HA writes."""
from __future__ import annotations

from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import hashlib
import json
import logging
import math
import os
import threading
import time

from planner import optimise, add_ev_envelope, peak_reserve
from sources import RawClient, bootstrap, build_profile, make_slots, inventory, fuse_ev, EVIDENCE_NAMES

VERSION='0.1.8'
PRICE_GAP_BLOCKERS={'current_price_interval_invalid','price_missing_now'}
PROMOTION_BLOCKERS=[
    'observer_has_no_actuator_adapter', 'prospective_soak_not_accepted',
    'inventory_and_hybrid_physics_need_calibration', 'limits_need_commissioned_contract',
    'ev_mode_coupling_and_trip_input_migration_need_review',
    'forecast_issue_time_and_error_calibration_incomplete',
    'handover_and_predecessor_cleanup_not_authorised',
]


def json_safe(value):
    if isinstance(value,float) and not math.isfinite(value):return None
    if isinstance(value,dict):return {k:json_safe(v) for k,v in value.items()}
    if isinstance(value,list):return [json_safe(v) for v in value]
    return value


def atomic(path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    with tmp.open('w') as f:
        json.dump(obj,f,allow_nan=False,separators=(',',':'));f.write('\n')
        f.flush();os.fsync(f.fileno())
    tmp.replace(path)


def read_json(path, fallback):
    try:return json.loads(path.read_text())
    except FileNotFoundError:return fallback
    except (ValueError,OSError):
        if path.exists():path.rename(path.with_suffix('.corrupt.'+str(time.time_ns())))
        return fallback


def public_result(result, now):
    """An old success cannot remain apparently current after a stopped worker."""
    value=dict(result)
    value['age_seconds']=round(max(0,now-value.get('generated_ts',now)),1)
    if value.get('valid_until',0)<=now:
        value['status']='expired'
        value['advisory_actionable']=False
    return value


class Shadow:
    def __init__(self, data, policy, client):
        self.data=Path(data);self.data.mkdir(parents=True,exist_ok=True)
        self.policy=policy;self.client=client
        self.profile=read_json(self.data/'profile.json',bootstrap(time.time()))
        # A restored status is intentionally never used as the new current plan.
        self.result={'status':'starting','generated_ts':time.time(),'valid_until':0,
                     'shadow_only':True,'actuation_path':'none','live_promotion_ready':False}
        self.lock=threading.Lock();self.last_archive=None;self.archived_valid=False
        self.last_heartbeat=time.time()
        # (mode, since_ts) of the last published advice, for advise() hysteresis.
        # Not persisted: a restart starts with no hold.
        self.advice=None
        self.policy_hash=hashlib.sha256(json.dumps(policy,sort_keys=True).encode()).hexdigest()
        h=hashlib.sha256()
        for filename in ('planner.py','sources.py','app.py','policy.json','ui.html'):
            h.update((Path(__file__).parent/filename).read_bytes())
        self.source_hash=h.hexdigest()

    def update_profile(self, now):
        if now-self.profile.get('generated_ts',0)<self.policy['profile_refresh_hours']*3600 and self.profile.get('mature'):
            return
        # Avoid repeatedly querying history when training fails or is immature.
        if now-getattr(self,'last_training_attempt',0)<21600:return
        self.last_training_attempt=now
        try:
            start=now-self.policy['history_days']*86400
            candidate=build_profile(self.client.history(start,now),start,now)
            if candidate['mature'] or not self.profile.get('mature'):
                self.profile=candidate;atomic(self.data/'profile.json',self.profile)
        except Exception as exc:
            logging.warning('load training failed (%s); retaining last profile',getattr(exc,'code',type(exc).__name__))

    def cycle(self, now=None):
        now=time.time() if now is None else now
        base=dict(version=VERSION,generated_ts=now,valid_until=now+120,
                  generated_at=datetime.fromtimestamp(now,timezone.utc).isoformat(),
                  shadow_only=True,actuation_path='none',live_promotion_ready=False,
                  advisory_actionable=False,promotion_blockers=PROMOTION_BLOCKERS,
                  policy_sha256=self.policy_hash,source_sha256=self.source_hash)
        options=read_json(self.data/'options.json',{'enabled':True,'interval_seconds':60})
        if not options.get('enabled',True):
            result=dict(base,status='disabled',blockers=['observer_disabled'])
        else:
            self.update_profile(now)
            states=self.client.states()
            base['evidence_missing_sources']=[k for k in EVIDENCE_NAMES if states[k]['state'] in ('unknown','unavailable',None)]
            try:
                e,f,c=inventory(states,now,self.policy)
                ev=fuse_ev(states,now,self.policy)
                central=add_ev_envelope(make_slots(states,self.profile,now,self.policy),ev,e/self.policy['capacity_kwh']*100,self.policy)
                stress=add_ev_envelope(make_slots(states,self.profile,now,self.policy,True),ev,e/self.policy['capacity_kwh']*100,self.policy)
                plan=optimise(central,e,f,c,self.policy,self.advice,peak_reserve(central,self.policy,stress))
                stressed=optimise(stress,e,f,c,self.policy)
                if self.advice is None or plan['advisory_mode']!=self.advice[0]:
                    self.advice=(plan['advisory_mode'],now)
                result=dict(base,status='observing' if self.profile['mature'] else 'warming',
                            valid_until=min(now+120,central[0].end),blockers=[],
                            profile=self.profile,ev=ev,central=plan,stress=stressed,
                            horizon_hours=(central[-1].end-now)/3600,
                            comparison='forecast_conditional_equal_EV_service_and_terminal_energy',
                            source_quality='state_age_proxy; solar_issue_time_unverified',
                            ev_envelope='fixed_conservative_policy_budget_not_actual_future_draw')
            except (ValueError,KeyError,TypeError,OverflowError) as exc:
                # Error messages here are fixed validation labels, never response bodies.
                reason=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
                result=dict(base,status='invalid',blockers=[reason],profile=self.profile)
            self.archive(now,states,result)
        atomic(self.data/'latest.json',result)
        self.publish(result)
        with self.lock:self.result=result;self.last_heartbeat=time.time()
        logging.info('cycle status=%s blockers=%s',result['status'],result.get('blockers',[]))
        return result

    def publish(self, result):
        """Mirror the headline plan into HA as sensor.brain5_plan (advisory only)."""
        send=getattr(self.client,'publish_plan',None)
        if send is None:return
        plan=result.get('central') or {}
        observing=result.get('status')=='observing'
        attrs=dict(friendly_name='Brain5 Plan',icon='mdi:solar-power',
                   status=result.get('status'),version=result.get('version'),
                   generated_at=result.get('generated_at'),
                   valid_until=datetime.fromtimestamp(result.get('valid_until',0),timezone.utc).isoformat(),
                   advisory_battery_kw=round(plan.get('advisory_battery_kw',0.0),3) if observing else None,
                   conditional_benefit_aud=round(plan.get('conditional_benefit_aud',0.0),4) if observing else None,
                   wear_cost_aud=round(plan.get('wear_cost_aud',0.0),4) if observing else None,
                   blockers=result.get('blockers',[]),shadow_only=result.get('shadow_only',True))
        try:send(plan.get('advisory_mode','Self Use') if observing else result.get('status','invalid'),json_safe(attrs))
        except Exception as exc:logging.warning('publish failed: %s',type(exc).__name__)

    def archive(self, now, states, result):
        # Per five-minute delivery bucket keep the first cycle and, if that one
        # was invalid, also the first valid plan. The first cycle after a
        # boundary often precedes Amber's new price, so keeping it alone would
        # record mostly invalid evidence. No location attrs/token.
        bucket=int(now//300);valid='central' in result
        if bucket==self.last_archive and (self.archived_valid or not valid):return
        day=datetime.fromtimestamp(now,timezone.utc).date().isoformat()
        path=self.data/('inputs-'+day+'.jsonl')
        entry=dict(observed_ts=now,version=VERSION,policy_sha256=self.policy_hash,
                   source_sha256=self.source_hash,inputs=states,
                   result=result)
        if not path.exists() or path.stat().st_size<self.policy['archive_max_mb_per_day']*1_000_000:
            with path.open('a') as f:f.write(json.dumps(json_safe(entry),allow_nan=False,separators=(',',':'))+'\n')
        self.last_archive=bucket;self.archived_valid=valid
        for old in self.data.glob('inputs-????-??-??.jsonl'):
            if now-old.stat().st_mtime>self.policy['archive_days']*86400:old.unlink()

    def snapshot(self):
        with self.lock:return public_result(self.result,time.time())


def handler(shadow):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            # Only Supervisor ingress or local health checks; no exposed host port.
            if self.client_address[0] not in ('172.30.32.2','127.0.0.1','::1'):
                self.send_error(403);return
            path=self.path.split('?',1)[0]
            if path=='/health':
                healthy=time.time()-shadow.last_heartbeat<600
                body=json.dumps({'worker_alive':healthy}).encode();code=200 if healthy else 503
                content_type='application/json'
            elif path=='/api/status':
                body=json.dumps(shadow.snapshot(),allow_nan=False).encode()
                code=200;content_type='application/json'
            elif path in ('/','/index.html'):
                body=(Path(__file__).parent/'ui.html').read_bytes();code=200;content_type='text/html; charset=utf-8'
            else:self.send_error(404);return
            self.send_response(code);self.send_header('Content-Type',content_type)
            self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        def log_message(self,*args):pass
    return Handler


def main():
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s')
    policy=json.loads((Path(__file__).parent/'policy.json').read_text())
    token=os.environ.get('SUPERVISOR_TOKEN')
    if not token:raise SystemExit('Supervisor token missing; cannot start observer')
    shadow=Shadow('/data',policy,RawClient(token))
    server=ThreadingHTTPServer(('0.0.0.0',8099),handler(shadow))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    while True:
        started=time.monotonic();result={}
        try:result=shadow.cycle()
        except Exception as exc:
            # Do not expose an exception body containing a URL, token or raw payload.
            logging.error('observer cycle failed (%s)',type(exc).__name__)
        options=read_json(Path('/data/options.json'),{})
        interval=max(30,min(300,int(options.get('interval_seconds',60))))
        # Between an interval boundary and Amber publishing its price there is
        # no current price. Look again soon instead of waiting a full cycle.
        if set(result.get('blockers',[]))&PRICE_GAP_BLOCKERS:
            interval=min(interval,policy['price_gap_retry_seconds'])
        time.sleep(max(1,interval-(time.monotonic()-started)))


if __name__=='__main__':main()
