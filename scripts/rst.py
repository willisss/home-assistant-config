import json, time
import paho.mqtt.client as mqtt
got = {}
def on_msg(c,u,m):
    got.setdefault(m.topic, []).append(m.payload.decode()[:600])
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, 'rst_'+str(int(time.time())))
c.username_pw_set('addons','xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei')
c.on_message = on_msg
c.connect('core-mosquitto',1883,30)
c.subscribe('zigbee2mqtt/bridge/info')
c.subscribe('zigbee2mqtt/bridge/response/restart')
c.subscribe('zigbee2mqtt/bridge/state')
c.loop_start()
time.sleep(2)
print('=== requesting Z2M restart ===')
c.publish('zigbee2mqtt/bridge/request/restart', '')
# wait for state offline -> online cycle
deadline = time.time() + 90
last_state = None
while time.time() < deadline:
    states = got.get('zigbee2mqtt/bridge/state', [])
    if states and states[-1] != last_state:
        last_state = states[-1]
        print('state:', last_state)
    time.sleep(1)
c.loop_stop()
infos = got.get('zigbee2mqtt/bridge/info', [])
if infos:
    info = json.loads(infos[-1])
    print('FINAL network:', json.dumps(info.get('network',{}), indent=2))
else:
    print('no info received')