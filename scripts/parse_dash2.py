import json
d = json.load(open("/config/.storage/lovelace.dashboard_brain4_shadow"))
v = d["data"]["config"]["views"]
for i,x in enumerate(v):
    print(f"\n===== View {i}: {x.get('title')} (path={x.get('path')}, type={x.get('type')}) =====")
    for k,sec in enumerate(x.get("sections") or []):
        print(f"\n  --- Section {k}: title={sec.get('title','(no title)')!r} ---")
        for j,c in enumerate(sec.get("cards") or []):
            t = c.get("type","?")
            title = c.get("title") or c.get("name") or c.get("heading") or ""
            ents = []
            if "entity" in c: ents.append(c["entity"])
            for e in (c.get("entities") or []):
                if isinstance(e,str): ents.append(e)
                elif isinstance(e,dict) and "entity" in e: ents.append(e["entity"])
            extra = ""
            if t == "markdown":
                content = (c.get("content") or "")[:60].replace("\n"," / ")
                extra = f" content={content!r}"
            print(f"    [{j}] {t} | {title!r}{extra}")
            for e in ents[:8]:
                print(f"          - {e}")
            if len(ents) > 8: print(f"          - ... +{len(ents)-8} more")