import json
d = json.load(open("/config/.storage/lovelace_resources"))
for r in d["data"]["items"]:
    print(r.get("url",""))