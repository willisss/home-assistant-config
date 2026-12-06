import json, time, paho.mqtt.client as mqtt
host="core-mosquitto"; user="addons"; pw="xohPh7jahbohjeeleiyiemohghai5weighie3Sej7jah1oob6waiphae5choo2ei"
renames=[
  ("0xa4c138bf7788fb68","laundry_fan"),
  ("0xa4c1380649a3591d","garage_presence_radar_1"),
  ("0xa4c1388a6d1d3ae1","garage_presence_radar_2"),
]
got={}
def on_msg(c,u,m):
    try: d=json.loads(m.payload.decode())
    except: return
    got[m.topic]=d
c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,"renamer_"+str(int(time.time())))
c.username_pw_set(user,pw); c.on_message=on_msg
c.connect(host,1883,60); c.loop_start()
c.subscribe("zigbee2mqtt/bridge/response/device/rename")
for old,new in renames:
    print(f"Rename {old} -> {new}")
    c.publish("zigbee2mqtt/bridge/request/device/rename", json.dumps({"from":old,"to":new}))
    t=time.time()
    while time.time()-t<10:
        if "zigbee2mqtt/bridge/response/device/rename" in got:
            r=got.pop("zigbee2mqtt/bridge/response/device/rename")
            print(" ->",r.get("status"),r.get("error",""))
            break
        time.sleep(0.2)
    else:
        print(" -> TIMEOUT")
c.loop_stop(); c.disconnect()
