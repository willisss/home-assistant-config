import json, time
import paho.mqtt.client as mqtt

FN = "blind.bedroom.lucia.bed"
result = {"set_response": None, "state_after": None}

def on_connect(c, u, f, rc, props=None):
    c.subscribe(f"zigbee2mqtt/{FN}")
    c.subscribe(f"zigbee2mqtt/{FN}/availability")

def on_message(c, u, msg):
    try:
        p = json.loads(msg.payload.decode())
    except:
        p = msg.payload.decode()
    if msg.topic == f"zigbee2mqtt/{FN}":
        result["state_after"] = p

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "settest")
c.username_pw_set("addons", "xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei")
c.on_connect = on_connect
c.on_message = on_message
c.connect("core-mosquitto", 1883, 30)
c.loop_start()
time.sleep(2)
# Issue a benign get (no movement) to test command path
c.publish(f"zigbee2mqtt/{FN}/get", json.dumps({"state": ""}))
time.sleep(15)
c.loop_stop()
c.disconnect()
print(json.dumps(result, indent=2, default=str))

