"""Raw-input adapter, GET-only API boundary, and independent load profile."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import math
import statistics
from urllib.parse import urlencode, quote, urlsplit, parse_qs
from urllib.request import Request, build_opener, HTTPRedirectHandler

from planner import Slot

BRISBANE = timezone(timedelta(hours=10), 'Australia/Brisbane')
IDS = {
    'buy': 'sensor.amber_general_price', 'sell': 'sensor.amber_feed_in_price',
    'buys': 'sensor.amber_general_forecast', 'sells': 'sensor.amber_feed_in_forecast',
    'solar_today': 'sensor.solcast_pv_forecast_forecast_today',
    'solar_tomorrow': 'sensor.solcast_pv_forecast_forecast_tomorrow',
    'soc': 'sensor.fox_battery_soc', 'floor': 'number.fox_min_soc_on_grid',
    'ceiling': 'number.fox_max_soc', 'load': 'sensor.fox_load_power',
    'ev_power': 'sensor.eva_teslamate_charger_power',
    'fleet_soc': 'sensor.eva_battery_level', 'fleet_plug': 'binary_sensor.eva_charge_cable',
    'home': 'device_tracker.eva_location', 'tm_soc': 'sensor.eva_teslamate_battery_level',
    'tm_plug': 'binary_sensor.eva_teslamate_plugged_in',
    'tm_health': 'binary_sensor.teslamate_running', 'ev_limit': 'number.eva_charge_current',
    'laundry_w': 'sensor.power_gpo_laundry', 'laundry_a': 'sensor.current_gpo_laundry',
    # Independent metering evidence, not inputs to the forecast optimiser.
    'pv1_kw': 'sensor.fox_pv1_power', 'pv2_kw': 'sensor.fox_pv2_power',
    'pv3_kw': 'sensor.fox_pv3_power', 'pv4_kw': 'sensor.fox_pv4_power',
    'grid_import_kw': 'sensor.fox_grid_consumption', 'grid_export_kw': 'sensor.fox_feed_in',
    'grid_import_total': 'sensor.fox_grid_consumption_energy_total',
    'grid_export_total': 'sensor.fox_feed_in_energy_total',
    'battery_charge_total': 'sensor.fox_battery_charge_total',
    'battery_discharge_total': 'sensor.fox_battery_discharge_total',
    'load_total': 'sensor.fox_load_power_total',
}
HISTORY_IDS = (IDS['load'], IDS['ev_power'])
EVIDENCE_NAMES=('pv1_kw','pv2_kw','pv3_kw','pv4_kw','grid_import_kw','grid_export_kw',
                'grid_import_total','grid_export_total','battery_charge_total',
                'battery_discharge_total','load_total')
ATTRS = {'unit_of_measurement','start_time','end_time','duration','per_kwh',
         'forecasts','detailedForecast','dataCorrect','max'}


def stamp(value):
    if not isinstance(value,str):
        raise ValueError('missing_timestamp')
    d = datetime.fromisoformat(value.replace('Z','+00:00'))
    if d.tzinfo is None:
        raise ValueError('naive_timestamp')
    return d.timestamp()


def number(value, low=-math.inf, high=math.inf):
    try:
        f = float(value)
    except (TypeError,ValueError):
        raise ValueError('invalid_numeric_input') from None
    if not math.isfinite(f) or not low <= f <= high:
        raise ValueError('out_of_range_input')
    return f


def age(s, now):
    return now - stamp(s.get('last_reported') or s.get('last_updated'))


def fresh(s, now, seconds, label):
    if not -5 <= age(s,now) <= seconds:
        raise ValueError(label+'_stale')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('unexpected_api_redirect')


PLAN_ENTITY='sensor.brain5_plan'


class RawClient:
    """No public generic request method. The only write is publish_plan(), to PLAN_ENTITY."""
    def __init__(self, token):
        self._token = token
        self._opener = build_opener(NoRedirect)

    def _get(self, path):
        url=urlsplit(path)
        history_ok=(url.path.startswith('/history/period/') and
                    set(parse_qs(url.query).get('filter_entity_id',[''])[0].split(','))==set(HISTORY_IDS)
                    and set(parse_qs(url.query))<= {'filter_entity_id','end_time','minimal_response','no_attributes'})
        if url.scheme or url.netloc or not (path.startswith('/states/') and path[8:] in IDS.values() or history_ok):
            raise ValueError('endpoint_not_allowed')
        req = Request('http://supervisor/core/api'+path,
                      headers={'Authorization':'Bearer '+self._token},method='GET')
        with self._opener.open(req,timeout=20) as response:
            return json.load(response)

    def publish_plan(self, state, attributes):
        """The only write: this add-on's own advisory entity. No other target."""
        body=json.dumps({'state':str(state)[:255],'attributes':attributes},allow_nan=False).encode()
        req=Request('http://supervisor/core/api/states/'+PLAN_ENTITY,data=body,
                    headers={'Authorization':'Bearer '+self._token,'Content-Type':'application/json'},method='POST')
        with self._opener.open(req,timeout=20) as response:
            response.read()

    def state(self, name):
        if name not in IDS:
            raise ValueError('source_not_allowed')
        s = self._get('/states/'+IDS[name])
        return {'state':s.get('state'),'last_updated':s.get('last_updated'),
                'last_reported':s.get('last_reported'),
                'attributes':{k:v for k,v in s.get('attributes',{}).items() if k in ATTRS}}

    def states(self):
        def one(name):
            try:
                return name,self.state(name)
            except Exception:
                return name,{'state':'unavailable','attributes':{}}
        with ThreadPoolExecutor(max_workers=4) as pool:
            return dict(pool.map(one,IDS))

    def history(self, start, end):
        query=urlencode({'filter_entity_id':','.join(HISTORY_IDS),
                         'end_time':datetime.fromtimestamp(end,timezone.utc).isoformat(),
                         'minimal_response':'true','no_attributes':'true'})
        return self._get('/history/period/'+quote(datetime.fromtimestamp(start,timezone.utc).isoformat(),safe='')+'?'+query)


def price_rows(state, now, current=False, max_age=900):
    # Amber reports the current price once per delivery interval, so its age
    # limit must exceed that interval. Exact containment below is what proves
    # the price belongs to the interval being delivered now.
    fresh(state,now,max_age,'price')
    a = state['attributes']
    if a.get('unit_of_measurement') != '$/kWh':
        raise ValueError('price_unit_mismatch')
    raw = [dict(a,per_kwh=state['state'])] if current else a.get('forecasts',[])
    result=[]
    for r in raw:
        start,end=stamp(r['start_time']),stamp(r['end_time'])
        duration=number(r.get('duration'),1,60)*60
        if abs((end-start)-duration)>1.01:
            raise ValueError('price_duration_mismatch')
        start=end-duration
        if end<=now:
            continue
        result.append((start,end,number(r['per_kwh'])))
    if current and (len(result)!=1 or not result[0][0]<=now<result[0][1]):
        raise ValueError('current_price_interval_invalid')
    return result


def clean_channel(rows, now):
    result=[]
    for row in sorted(set(rows)):
        if result and row[0] < result[-1][1]-.01:
            # Exact identical duplicate is removed by the set above.
            raise ValueError('conflicting_price_overlap')
        result.append(row)
    if not result or not result[0][0]<=now<result[0][1]:
        raise ValueError('price_missing_now')
    for a,b in zip(result,result[1:]):
        if abs(a[1]-b[0])>.01:
            raise ValueError('price_coverage_gap')
    return result


def solar_rows(states, now, low=False):
    result=[]
    for name in ('solar_today','solar_tomorrow'):
        s=states[name];fresh(s,now,86400,'solar')
        if s['attributes'].get('dataCorrect') is not True:
            raise ValueError('solar_quality_invalid')
        for r in s['attributes'].get('detailedForecast',[]):
            t=stamp(r['period_start'])
            key='pv_estimate10' if low else 'pv_estimate'
            result.append((t,t+1800,number(r.get(key),0,40)))
    return clean_channel([x for x in result if x[1]>now],now)


def fuse_ev(states, now, p):
    tm = states['tm_health']['state']=='on'
    def fleet_valid(name, valid):
        try:
            return states[name]['state'] in valid and -5<=age(states[name],now)<=1800
        except ValueError:
            return False
    fp=fleet_valid('fleet_plug',('on','off'))
    tp=tm and states['tm_plug']['state'] in ('on','off')
    plug=(states['tm_plug']['state'] if tp and (not fp or states['tm_plug']['state']!=states['fleet_plug']['state'])
          else states['fleet_plug']['state'] if fp else None)
    soc=None
    try:
        fresh(states['fleet_soc'],now,1800,'fleet_soc')
        soc=number(states['fleet_soc']['state'],0,100)
    except ValueError:
        if tm:
            try:soc=number(states['tm_soc']['state'],0,100)
            except ValueError:pass
    home=fleet_valid('home',('home',))
    # When unplugged, no driving-coordinate or current-source assumption is needed.
    home_known=plug=='off' or fleet_valid('home',('home','not_home'))
    try:cap=number(states['ev_limit']['attributes'].get('max'),.1,80)
    except ValueError:cap=0.
    laundry='unknown'
    try:
        w=number(states['laundry_w']['state'],0,12000)
        a=number(states['laundry_a']['state'],0,80)
        laundry=('Heavy' if w>=p['laundry_heavy_w'] or a>=p['laundry_heavy_a'] else
                 'Active' if w>=p['laundry_active_w'] else 'Idle')
    except ValueError:pass
    return dict(known=plug is not None and soc is not None and home_known and cap>0,
                soc=soc,plugged=plug=='on',home=home,laundry=laundry,max_amps=cap,
                policy_target_pct=p['ev_target_pct'],trip=p['ev_trip'])


def make_slots(states, profile, now, p, low=False):
    live,ahead=p['current_price_max_age_s'],p['price_forecast_max_age_s']
    buy=clean_channel(price_rows(states['buy'],now,True,live)+price_rows(states['buys'],now,False,ahead),now)
    sell=clean_channel(price_rows(states['sell'],now,True,live)+price_rows(states['sells'],now,False,ahead),now)
    # Solcast's site (6 kW, north, 10 deg) over-forecasts this array; scale it
    # to measured output. Applied here only: Brain4 has its own 35% haircut.
    scale=float(p.get('solar_scale',1.0))
    solar=[(a,b,kw*scale) for a,b,kw in solar_rows(states,now,low)]
    end=min(now+p['max_horizon_hours']*3600,buy[-1][1],sell[-1][1],solar[-1][1])
    if end-now < p['min_horizon_hours']*3600:
        raise ValueError('forecast_horizon_too_short')
    cuts=sorted({now,end}|{t for seq in (buy,sell,solar) for row in seq for t in row[:2] if now<t<end})
    index=[0,0,0];out=[]
    fresh(states['load'],now,180,'house_load')
    if any(states[k]['attributes'].get('unit_of_measurement')!='kW' for k in ('load','ev_power')):
        raise ValueError('power_unit_mismatch')
    current=number(states['load']['state'],0,30)
    ev_now=number(states['ev_power']['state'],0,25)
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        vals=[]
        for j,seq in enumerate((buy,sell,solar)):
            while index[j]+1<len(seq) and seq[index[j]][1]<=a+.01:index[j]+=1
            r=seq[index[j]]
            if r[0]>a+.01 or r[1]<b-.01:raise ValueError('delivery_coverage_gap')
            vals.append(r[2])
        d=datetime.fromtimestamp(a,BRISBANE);bucket=d.hour*2+(d.minute//30)
        key='p90_kw' if low else 'p50_kw'
        load=profile[key][bucket]
        if i==0:load=max(0.,current-ev_now)
        out.append(Slot(a,b,vals[0],vals[1],vals[2],load))
    return out


def inventory(states, now, p):
    fresh(states['soc'],now,21600,'battery_soc')
    soc=number(states['soc']['state'],0,100)
    floor=max(p['reserve_pct'],number(states['floor']['state'],0,100))
    ceiling=min(p['max_soc_pct'],number(states['ceiling']['state'],0,100))
    initial=max(0.,(soc-p['soc_uncertainty_pct'])/100*p['capacity_kwh'])
    # SoC at or below the reserve is planned as a recovery (no discharge until
    # the floor is regained), not refused. Only an incoherent envelope is.
    if ceiling<floor:
        raise ValueError('battery_outside_policy_envelope')
    return initial,floor/100*p['capacity_kwh'],ceiling/100*p['capacity_kwh']


def bootstrap(now):
    return dict(generated_ts=now,mature=False,method='labelled_1kw_bootstrap',
                p50_kw=[1.]*48,p90_kw=[1.5]*48,sample_days=[0]*48)


def build_profile(history, start, end):
    """Integrate joint held raw states; missing or invalid data is excluded."""
    events=[]
    for series in history:
        if not series:continue
        entity=series[0].get('entity_id')
        if entity not in HISTORY_IDS:continue
        for row in series:
            try:
                t=stamp(row.get('last_changed') or row.get('last_updated'))
                v=number(row['state'],0,30)
            except ValueError:
                try:t=stamp(row.get('last_changed') or row.get('last_updated'))
                except ValueError:continue
                v=None
            events.append((t,entity,v))
    events.sort(key=lambda r:r[0])
    values={};buckets={};cursor=start
    def integrate(a,b):
        if len(values)!=2 or any(v is None for v in values.values()):return
        power=max(0.,values[HISTORY_IDS[0]]-values[HISTORY_IDS[1]])
        while a<b:
            d=datetime.fromtimestamp(a,BRISBANE)
            boundary=(d.replace(minute=(d.minute//30)*30,second=0,microsecond=0)+timedelta(minutes=30)).timestamp()
            z=min(b,boundary);key=(d.date().isoformat(),d.hour*2+d.minute//30)
            energy,seconds=buckets.get(key,(0.,0.))
            buckets[key]=(energy+power*(z-a)/3600,seconds+z-a)
            a=z
    for t,entity,value in events:
        if t>end:break
        if t>start:integrate(cursor,t)
        values[entity]=value
        cursor=max(start,t)
    integrate(cursor,end)
    groups=[[] for _ in range(48)]
    for (day,bucket),(energy,seconds) in buckets.items():
        if seconds>=1440:groups[bucket].append(energy/(seconds/3600))
    mature=all(len(v)>=3 for v in groups)
    def quantile(v,q):
        a=sorted(v);pos=(len(a)-1)*q;i=int(pos)
        return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(pos-i)
    return dict(generated_ts=end,mature=mature,method='independent_time_weighted_half_hour',
                sample_days=[len(x) for x in groups],
                p50_kw=[statistics.median(x) if len(x)>=3 else 1. for x in groups],
                p90_kw=[quantile(x,.9) if len(x)>=3 else 1.5 for x in groups])
