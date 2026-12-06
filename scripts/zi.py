import json, time
import paho.mqtt.client as mqtt
got = {}
def on_msg(c,u,m):
    got[m.topic] = m.payload.decode()
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, 'info_'+str(int(time.time())))
c.username_pw_set('addons','xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei')
c.on_message = on_msg
c.connect('core-mosquitto',1883,30)
c.subscribe('zigbee2mqtt/bridge/info')
c.loop_start(); time.sleep(4); c.loop_stop()
info = json.loads(got.get('zigbee2mqtt/bridge/info','{}'))
net = info.get('network', {})
print('network:', json.dumps(net, indent=2))
print('coordinator:', json.dumps(info.get('coordinator',{}), indent=2)[:400])
print('version:', info.get('version'))