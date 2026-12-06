import json, time, paho.mqtt.client as mqtt
host="core-mosquitto"; user="addons"; pw="xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei"
renames=[
  ("router.zigbee.diningroom","router_zigbee_diningroom"),
  ("sensor.env.office","sensor_env_office"),
  ("sensor.env.bathroom.lucia","sensor_env_bathroom_lucia"),
  ("sensor.env.bathroom.ensuite","sensor_env_bathroom_ensuite"),
  ("sensor.env.bedroom.lucia","sensor_env_bedroom_lucia"),
  ("button.bedroom.master.amy","button_bedroom_master_amy"),
  ("button.bedroom.master.rich","button_bedroom_master_rich"),
  ("button.garage.left","button_garage_left"),
  ("button.garage.right","button_garage_right"),
  ("button.dining","button_dining"),
  ("button.lucia","button_lucia"),
  ("sensor.door.laundry","sensor_door_laundry"),
  ("sensor.door.backyard.gate","sensor_door_backyard_gate"),
]
got={}
def on_msg(c,u,m):
    try: d=json.loads(m.payload.decode())
    except: return
    got.setdefault(m.topic,[]).append(d)
c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,"renamer_"+str(int(time.time())))
c.username_pw_set(user,pw); c.on_message=on_msg
c.connect(host,1883,60); c.loop_start()
c.subscribe("zigbee2mqtt/bridge/response/device/rename")
ok=fail=0
for old,new in renames:
    got.pop("zigbee2mqtt/bridge/response/device/rename",None)
    c.publish("zigbee2mqtt/bridge/request/device/rename", json.dumps({"from":old,"to":new}))
    t=time.time(); status=None
    while time.time()-t<15:
        if "zigbee2mqtt/bridge/response/device/rename" in got:
            r=got["zigbee2mqtt/bridge/response/device/rename"][-1]
            status=r.get("status"); err=r.get("error","")
            break
        time.sleep(0.3)
    print(f"{old:42s} -> {new:30s}  {status}  {err if status!='ok' else ''}")
    if status=="ok": ok+=1
    else: fail+=1
print(f"\nTOTAL: {ok} ok, {fail} fail")
c.loop_stop(); c.disconnect()
