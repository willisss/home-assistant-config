import json, time
import paho.mqtt.client as mqtt
got = {}
def on_msg(c,u,m):
    got.setdefault(m.topic, []).append(m.payload.decode()[:500])
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, 'mig_'+str(int(time.time())))
c.username_pw_set('addons','xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei')
c.on_message = on_msg
c.connect('core-mosquitto',1883,30)
c.subscribe('zigbee2mqtt/bridge/info')
c.subscribe('zigbee2mqtt/bridge/response/options')
c.subscribe('zigbee2mqtt/bridge/logging')
c.loop_start()
time.sleep(2)
print('=== publishing channel change to 25 ===')
c.publish('zigbee2mqtt/bridge/request/options', json.dumps({'options':{'advanced':{'channel':25}}}))
# wait for response
for _ in range(30):
    if 'zigbee2mqtt/bridge/response/options' in got:
        break
    time.sleep(1)
print('options response:', got.get('zigbee2mqtt/bridge/response/options'))
# wait for migration log lines
print('=== waiting 60s for migration log + new bridge info ===')
time.sleep(60)
c.loop_stop()
# print latest bridge info
infos = got.get('zigbee2mqtt/bridge/info', [])
if infos:
    info = json.loads(infos[-1])
    print('network now:', json.dumps(info.get('network',{}), indent=2))
# print interesting log lines
logs = got.get('zigbee2mqtt/bridge/logging', [])
relevant = [l for l in logs if any(k in l.lower() for k in ['channel','migrat','restart','option'])]
print('=== relevant log lines ===')
for l in relevant[-30:]:
    print(l)