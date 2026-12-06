import json, time, sys
import paho.mqtt.client as mqtt

devices = []
networkmap = None
done = {'devices': False, 'map': False}

def on_msg(c, u, m):
    global devices, networkmap
    if m.topic == 'zigbee2mqtt/bridge/devices':
        devices = json.loads(m.payload)
        done['devices'] = True
    elif m.topic == 'zigbee2mqtt/bridge/response/networkmap':
        try:
            r = json.loads(m.payload)
            networkmap = r.get('data', {}).get('value', r)
            done['map'] = True
        except Exception as e:
            print('map parse err:', e, file=sys.stderr)

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, 'audit_'+str(int(time.time())))
c.username_pw_set('addons', 'xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei')
c.on_message = lambda cl,u,m: on_msg(cl,u,m)
c.connect('core-mosquitto', 1883, 30)
c.subscribe('zigbee2mqtt/bridge/devices')
c.subscribe('zigbee2mqtt/bridge/response/networkmap')
c.loop_start()
time.sleep(2)
c.publish('zigbee2mqtt/bridge/request/networkmap', json.dumps({'type':'raw','routes':False}))
for _ in range(120):
    if done['devices'] and done['map']:
        break
    time.sleep(1)
c.loop_stop()

print('devices:', len(devices))
if not isinstance(networkmap, dict):
    print('no map:', type(networkmap)); sys.exit(0)

by_ieee = {d['ieee_address']: d for d in devices}
links = networkmap.get('links', [])
nodes = networkmap.get('nodes', [])
print('links:', len(links), 'nodes:', len(nodes))

routers = [d for d in devices if d.get('type')=='Router']
ends = [d for d in devices if d.get('type')=='EndDevice']
print('routers:', len(routers), 'end_devices:', len(ends))

# weak links
weak = []
for l in links:
    src = l.get('source',{}).get('ieeeAddr')
    tgt = l.get('target',{}).get('ieeeAddr')
    lqi = l.get('lqi', 0)
    rel = l.get('relationship', '?')
    sn = by_ieee.get(src,{}).get('friendly_name', src)
    tn = by_ieee.get(tgt,{}).get('friendly_name', tgt)
    if lqi < 50:
        weak.append((lqi, sn, tn, rel))

print('\n=== WEAK LINKS lqi<50 (count={0}) ==='.format(len(weak)))
for lqi, sn, tn, rel in sorted(weak):
    rn = {0:'parent',1:'child',2:'sibling'}.get(rel,str(rel))
    print('  lqi={0:3d}  {1} -> {2}  rel={3}'.format(lqi, sn, tn, rn))

# children counts
parent_counts = {}
for l in links:
    if l.get('relationship') == 1:
        p = by_ieee.get(l.get('source',{}).get('ieeeAddr'),{}).get('friendly_name','?')
        parent_counts[p] = parent_counts.get(p,0)+1

print('\n=== ROUTER CHILD COUNTS ===')
for r in routers:
    fn = r.get('friendly_name')
    n = parent_counts.get(fn, 0)
    md = (r.get('definition',{}) or {}).get('model','?')
    vendor = (r.get('definition',{}) or {}).get('vendor','?')
    print('  {0:40s} children={1:2d}  {2} {3}'.format(fn, n, vendor, md))

# coordinator children
coord = [d for d in devices if d.get('type')=='Coordinator']
if coord:
    cn = parent_counts.get(coord[0].get('friendly_name','Coordinator'),0)
    print('  Coordinator children: {0}'.format(cn))

# orphan routers
print('\n=== ROUTERS WITH NO OUTBOUND LINKS ===')
for r in routers:
    has = any(l.get('source',{}).get('ieeeAddr') == r['ieee_address'] for l in links)
    if not has:
        print('  {0}  ({1})'.format(r.get('friendly_name'), r['ieee_address']))

# end devices and where they parent
print('\n=== END DEVICE PARENTS (lqi from end-device side) ===')
ed_parent = {}
for l in links:
    src_ieee = l.get('source',{}).get('ieeeAddr')
    src = by_ieee.get(src_ieee,{})
    if src.get('type') == 'EndDevice' and l.get('relationship') == 0:
        ed_parent[src.get('friendly_name')] = (by_ieee.get(l.get('target',{}).get('ieeeAddr'),{}).get('friendly_name','?'), l.get('lqi',0))
for ed in ends:
    fn = ed.get('friendly_name')
    p, q = ed_parent.get(fn, ('?',-1))
    pwr = ed.get('power_source','?')
    print('  {0:40s} parent={1:30s} lqi={2:3d}  pwr={3}'.format(fn, p, q, pwr))

# vendor breakdown of routers (some Tuya are notoriously bad)
print('\n=== ROUTER VENDOR BREAKDOWN ===')
vc = {}
for r in routers:
    v = (r.get('definition',{}) or {}).get('vendor','?')
    vc[v] = vc.get(v,0)+1
for v,n in sorted(vc.items(), key=lambda x:-x[1]):
    print('  {0:25s} {1}'.format(v, n))