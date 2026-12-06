import json
d = json.load(open("/config/.storage/lovelace.dashboard_brain4_shadow"))
v = d["data"]["config"]["views"]
print("views:", len(v))
for i,x in enumerate(v):
    cards = x.get("cards") or []
    sections = x.get("sections") or []
    print(f"  {i}: title={x.get('title','')!r} path={x.get('path','')!r} cards={len(cards)} sections={len(sections)} type={x.get('type','default')}")
    for j,c in enumerate(cards):
        t = c.get("type","?")
        title = c.get("title") or c.get("name") or ""
        ents = []
        if "entity" in c: ents.append(c["entity"])
        for e in (c.get("entities") or []):
            if isinstance(e,str): ents.append(e)
            elif isinstance(e,dict) and "entity" in e: ents.append(e["entity"])
        print(f"     [{j}] {t} | {title!r} | {len(ents)} entities")