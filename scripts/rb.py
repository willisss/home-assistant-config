import json, time
import paho.mqtt.client as mqtt

OLD = "0x4c97a1fffe594042"
NEW = "blind.bedroom.lucia.bed"
done = {"resp": None}

def on_connect(c, u, f, rc, props=None):
    c.subscribe("zigbee2mqtt/bridge/response/device/rename")

def on_message(c, u, msg):
    done["resp"] = json.loads(msg.payload.decode())

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "rn-blind")
c.username_pw_set("addons", "xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei")
c.on_connect = on_connect
c.on_message = on_message
c.connect("core-mosquitto", 1883, 30)
c.loop_start()
time.sleep(2)
c.publish("zigbee2mqtt/bridge/request/device/rename",
          json.dumps({"from": OLD, "to": NEW}))
t0 = time.time()
while time.time() - t0 < 20:
    if done["resp"] is not None:
        break
    time.sleep(0.5)
c.loop_stop()
c.disconnect()
print(json.dumps(done["resp"], indent=2))

