import json, time
import paho.mqtt.client as mqtt

IEEE = "0x4c97a1fffe594042"
result = {"map": None, "raw_links": []}

def on_connect(c, u, f, rc, props=None):
    c.subscribe("zigbee2mqtt/bridge/response/networkmap")

def on_message(c, u, msg):
    p = json.loads(msg.payload.decode())
    result["map"] = p

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "nm")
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
    print(json.dumps({"error": "networkmap timed out after 180s"}))
else:
    data = result["map"].get("data", {}).get("value", {})
    nodes = data.get("nodes", [])
    links = data.get("links", [])
    target = None
    for n in nodes:
        if n.get("ieeeAddr") == IEEE:
            target = n
            break
    parents = []
    for l in links:
        if l.get("source", {}).get("ieeeAddr") == IEEE or l.get("sourceIeeeAddr") == IEEE:
            parents.append({
                "to": l.get("target", {}).get("ieeeAddr") or l.get("targetIeeeAddr"),
                "to_name": l.get("target", {}).get("friendlyName") or l.get("targetNetworkAddress"),
                "lqi": l.get("lqi"),
                "depth": l.get("depth"),
                "relationship": l.get("relationship"),
                "linkType": l.get("linkType"),
            })
        if l.get("target", {}).get("ieeeAddr") == IEEE or l.get("targetIeeeAddr") == IEEE:
            parents.append({
                "from": l.get("source", {}).get("ieeeAddr") or l.get("sourceIeeeAddr"),
                "from_name": l.get("source", {}).get("friendlyName") or l.get("sourceNetworkAddress"),
                "lqi": l.get("lqi"),
                "depth": l.get("depth"),
                "relationship": l.get("relationship"),
                "linkType": l.get("linkType"),
            })
    print(json.dumps({
        "node_found": target is not None,
        "node": target,
        "links_involving_blind": parents,
        "total_nodes": len(nodes),
        "total_links": len(links),
        "status": result["map"].get("status"),
    }, indent=2, default=str))

