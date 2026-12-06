import json, time
import paho.mqtt.client as mqtt

IEEE = "0x4c97a1fffe594042"
result = {"device_info": None, "interview_response": None}

def on_connect(c, u, f, rc, props=None):
    c.subscribe("zigbee2mqtt/bridge/devices")
    c.subscribe("zigbee2mqtt/bridge/response/device/interview")

def on_message(c, u, msg):
    t = msg.topic
    payload = json.loads(msg.payload.decode())
    if t == "zigbee2mqtt/bridge/devices":
        for d in payload:
            if d.get("ieee_address") == IEEE:
                result["device_info"] = {
                    "friendly_name": d.get("friendly_name"),
                    "type": d.get("type"),
                    "power_source": d.get("power_source"),
                    "interview_completed": d.get("interview_completed"),
                    "disabled": d.get("disabled"),
                    "network_address": d.get("network_address"),
                    "model_id": d.get("model_id"),
                    "manufacturer": d.get("manufacturer"),
                }
                break
    elif t == "zigbee2mqtt/bridge/response/device/interview":
        result["interview_response"] = payload

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "diag2")
c.username_pw_set("addons", "xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei")
c.on_connect = on_connect
c.on_message = on_message
c.connect("core-mosquitto", 1883, 30)
c.loop_start()
time.sleep(3)
c.publish("zigbee2mqtt/bridge/request/device/interview", json.dumps({"id": IEEE}))
t0 = time.time()
while time.time() - t0 < 25:
    if result["interview_response"] is not None and result["device_info"] is not None:
        break
    time.sleep(0.5)
c.loop_stop()
c.disconnect()
print(json.dumps(result, indent=2))

