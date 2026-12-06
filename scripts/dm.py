import json, time
import paho.mqtt.client as mqtt

IEEE = "0x00158d00054239ab"
result = {"map": None}

def on_connect(c, u, f, rc, props=None):
    c.subscribe("zigbee2mqtt/bridge/response/networkmap")

def on_message(c, u, msg):
    p = json.loads(msg.payload.decode())
    result["map"] = p

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "nm2")
c.username_pw_set("addons", "xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei")
c.on_connect = on_connect
c.on_message = on_message
c.connect("core-mosquitto", 1883, 30)
c.loop_start()
time.sleep(2)
c.publish("zigbee2mqtt/bridge/request/networkmap", json.dumps({"type": "raw", "routes": False}))
t0 = time.time()
while time.time() - t0 < 180:
    if result["map"] is not None:
        break
    time.sleep(1)
c.loop_stop()
c.disconnect()

if result["map"] is None:
    print(json.dumps({"error": "timeout"}))
else:
    data = result["map"].get("data", {}).get("value", {})
    nodes = data.get("nodes", [])
    links = data.get("links", [])
    target = next((n for n in nodes if n.get("ieeeAddr") == IEEE), None)
    parents = []
    for l in links:
        s = l.get("source", {}).get("ieeeAddr") or l.get("sourceIeeeAddr")
        t = l.get("target", {}).get("ieeeAddr") or l.get("targetIeeeAddr")
        if s == IEEE or t == IEEE:
            parents.append({
                "from": s, "to": t,
                "lqi": l.get("lqi"),
                "depth": l.get("depth"),
                "relationship": l.get("relationship"),
            })
    last_seen_ts = target.get("lastSeen") if target else None
    if last_seen_ts:
        import datetime
        last_seen_iso = datetime.datetime.fromtimestamp(last_seen_ts/1000, tz=datetime.timezone.utc).isoformat()
    else:
        last_seen_iso = None
    print(json.dumps({
        "node_found": target is not None,
        "friendly_name": target.get("friendlyName") if target else None,
        "lastSeen": last_seen_iso,
        "links_involving_door": parents,
    }, indent=2, default=str))

