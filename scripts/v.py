import json
d = json.load(open("/config/.storage/lovelace.dashboard_brain4_shadow"))
print("version =", d["version"])
print("key     =", d["key"])
print("title   =", d["data"]["config"].get("title"))
print("views   =", [v["title"] + " (" + v["path"] + ")" for v in d["data"]["config"]["views"]])