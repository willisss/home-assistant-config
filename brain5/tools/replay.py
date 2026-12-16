"""Replay Brain5 cycles over a past window from HA history (read-only).

usage: python3 -I replay.py APP_DIR START END [step_s] [policy_override.json]
START/END are ISO times with offset, e.g. 2026-12-16T17:00:30+10:00. Each
cycle takes ~4 s, so keep windows short or steps long.
The recorder drops Solcast detailedForecast and the EV limit 'max': solar is
rebuilt from Solcast's own cache (/config/solcast_solar/solcast.json, which
keeps past periods) and 'max' uses its current value. Amber writes no recorder
row when the price repeats, so a missing current interval is filled from the
latest earlier forecast snapshot. The last cycle's result is written to
$REPLAY_OUT (default /tmp/brain5_replay_last.json).
"""
import sys, os, json, copy, tempfile, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta

app_dir, start_s, end_s = sys.argv[1:4]
step = int(sys.argv[4]) if len(sys.argv) > 4 else 60
override = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else {}
sys.path.insert(0, app_dir)
import sources, app  # noqa: E402

TOKEN = os.environ['SUPERVISOR_TOKEN']
BNE = timezone(timedelta(hours=10))


def get(path):
    req = urllib.request.Request('http://supervisor/core/api' + path,
                                 headers={'Authorization': 'Bearer ' + TOKEN})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


t0 = datetime.fromisoformat(start_s).timestamp()
t1 = datetime.fromisoformat(end_s).timestamp()
ids = list(sources.IDS.values())
q = urllib.parse.urlencode({'filter_entity_id': ','.join(ids),
                            'end_time': datetime.fromtimestamp(t1, timezone.utc).isoformat()})
hist_start = datetime.fromtimestamp(t0 - 6 * 3600, timezone.utc).isoformat()
hist = get('/history/period/' + urllib.parse.quote(hist_start, safe='') + '?' + q)
series = {s[0]['entity_id']: s for s in hist if s}
# History entries after the first omit attributes when unchanged? They carry them
# with full response; carry the last non-empty attributes forward to be safe.
live = {n: get('/states/' + e) for n, e in sources.IDS.items()}
# Solcast's own cache keeps past periods (last forecast issued for each), so a
# past day can be rebuilt; the recorder drops detailedForecast.
SOLAR = {}
for site in json.load(open('/config/solcast_solar/solcast.json'))['siteinfo'].values():
    for f in site['forecasts']:
        st = datetime.fromisoformat(f['period_start']).astimezone(BNE)
        rows = SOLAR.setdefault(st.date(), {})
        r = rows.setdefault(st.isoformat(), {'period_start': st.isoformat(), 'pv_estimate': 0.0,
                                             'pv_estimate10': 0.0, 'pv_estimate90': 0.0})
        for k in ('pv_estimate', 'pv_estimate10', 'pv_estimate90'):
            r[k] += f.get(k, 0.0)
SOLAR = {d: sorted(v.values(), key=lambda r: r['period_start']) for d, v in SOLAR.items()}


def snapshot(now):
    out = {}
    for name, eid in sources.IDS.items():
        rows = series.get(eid, [])
        cur, attrs = None, {}
        for r in rows:
            if datetime.fromisoformat(r.get('last_updated') or r['last_changed']).timestamp() > now:
                break
            cur = r
            if r.get('attributes'):
                attrs = r['attributes']
        if cur is None:
            out[name] = {'state': 'unavailable', 'attributes': {}}
            continue
        a = {k: v for k, v in attrs.items() if k in sources.ATTRS}
        if name in ('solar_today', 'solar_tomorrow'):
            day = datetime.fromtimestamp(now, BNE).date() + timedelta(days=0 if name == 'solar_today' else 1)
            a['detailedForecast'] = SOLAR.get(day, [])
            a['dataCorrect'] = live[name]['attributes'].get('dataCorrect')
        if name == 'ev_limit' and 'max' in live[name]['attributes']:
            a['max'] = live[name]['attributes']['max']
        lu = cur.get('last_updated') or cur['last_changed']
        if name in ('buy', 'sell', 'buys', 'sells'):
            rep = lu  # prices: keep real age so freshness/containment checks are honest
        else:
            rep = datetime.fromtimestamp(now - 5, timezone.utc).isoformat()
        out[name] = {'state': cur['state'], 'last_updated': lu, 'last_reported': rep,
                     'attributes': a}
    # Amber's price entity writes no recorder row when the price repeats in the
    # next interval, so the current interval can be missing from history. Fill
    # it from the forecast snapshot that covers now (same 5-min interval data).
    for cur_name, fc_name in (('buy', 'buys'), ('sell', 'sells')):
        a = out[cur_name].get('attributes') or {}
        try:
            end = datetime.fromisoformat(a['end_time']).timestamp()
        except Exception:
            continue
        if end > now:
            continue
        cands = []
        for row in reversed(series.get(sources.IDS[fc_name], [])):
            if datetime.fromisoformat(row.get('last_updated') or row['last_changed']).timestamp() > now:
                continue
            cands += (row.get('attributes') or {}).get('forecasts', [])
            if len(cands) > 400:
                break
        for f in cands:
            fs = datetime.fromisoformat(f['start_time']).timestamp()
            fe = datetime.fromisoformat(f['end_time']).timestamp()
            if fs - 60 <= now < fe:
                a = dict(a, start_time=f['start_time'], end_time=f['end_time'],
                         duration=f.get('duration', a.get('duration')))
                out[cur_name] = dict(out[cur_name], state=str(f['per_kwh']), attributes=a,
                                     last_updated=datetime.fromtimestamp(fs, timezone.utc).isoformat(),
                                     last_reported=datetime.fromtimestamp(fs, timezone.utc).isoformat())
                break
    return out


class Fake:
    def __init__(self):
        self.real = sources.RawClient(TOKEN)
        self.now = None

    def states(self):
        return snapshot(self.now)

    def history(self, start, end):
        return self.real.history(start, end)

    def publish_plan(self, state, attributes):
        pass


policy = json.load(open(os.path.join(app_dir, 'policy.json')))
policy.update(override)
client = Fake()
data = tempfile.mkdtemp()
sh = app.Shadow(data, policy, client)
prev = None
t = t0
while t <= t1:
    client.now = t
    r = sh.cycle(t)
    c = r.get('central') or {}
    mode = c.get('advisory_mode', r.get('status'))
    sched = c.get('schedule') or []
    soc = (c.get('initial_kwh', 0) / policy['capacity_kwh'] * 100) if c else None
    loc = datetime.fromtimestamp(t, BNE).strftime('%H:%M')
    if mode != prev or (int(t - t0) % 1800 == 0):
        ex = sum(x['export_kwh'] for x in sched if x['end'] <= t + 4 * 3600)
        im = sum(x['import_kwh'] for x in sched if x['end'] <= t + 4 * 3600)
        print(loc, mode, 'soc=%.0f' % soc if soc is not None else '', r.get('blockers', ''),
              'next4h export=%.1f import=%.1f' % (ex, im))
        if '--plan' in sys.argv and c:
            for x in sched[::3]:
                if x['end'] > t + 26 * 3600:
                    break
            prev_plan = sched
    prev = mode
    t += step
if '--plan' in sys.argv:
    print(json.dumps({'last_plan_at': loc}))
json.dump(r, open(os.environ.get('REPLAY_OUT', os.path.join(tempfile.gettempdir(), 'brain5_replay_last.json')), 'w'))
