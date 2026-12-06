import MySQLdb, MySQLdb.cursors, yaml, json
s = yaml.safe_load(open('/config/secrets.yaml').read())
c = MySQLdb.connect(host='core-mariadb', user='homeassistant', passwd=s['brain4_recorder_db_password'], db='homeassistant', cursorclass=MySQLdb.cursors.DictCursor)
cur = c.cursor()

print('=== brain4 events last 2h ===')
cur.execute("SELECT et.event_type, COUNT(*) AS n, FROM_UNIXTIME(MAX(e.time_fired_ts)) AS last_at FROM events e JOIN event_types et ON e.event_type_id=et.event_type_id WHERE et.event_type LIKE 'brain4_%' AND e.time_fired_ts > UNIX_TIMESTAMP(NOW())-7200 GROUP BY et.event_type")
for r in cur.fetchall(): print(' ', r)

print()
print('=== decision_log payload (latest) ===')
cur.execute("SELECT FROM_UNIXTIME(e.time_fired_ts) AS t, ed.shared_data FROM events e JOIN event_types et ON e.event_type_id=et.event_type_id JOIN event_data ed ON e.data_id=ed.data_id WHERE et.event_type='brain4_decision_log' ORDER BY e.time_fired_ts DESC LIMIT 1")
row = cur.fetchone()
if row:
    d = json.loads(row['shared_data'])
    print('  fired:', row['t'])
    print('  keys:', sorted(d.keys()))
    for k,v in d.items(): print(f'    {k} = {v}')

print()
print('=== forecast_snapshot payload (latest) ===')
cur.execute("SELECT FROM_UNIXTIME(e.time_fired_ts) AS t, ed.shared_data FROM events e JOIN event_types et ON e.event_type_id=et.event_type_id JOIN event_data ed ON e.data_id=ed.data_id WHERE et.event_type='brain4_forecast_snapshot' ORDER BY e.time_fired_ts DESC LIMIT 1")
row = cur.fetchone()
if row:
    d = json.loads(row['shared_data'])
    print('  fired:', row['t'])
    print('  keys:', sorted(d.keys()))
    for k,v in d.items():
        sv = str(v); print(f'    {k} = {sv[:100]}{"..." if len(sv)>100 else ""}')

print()
print('=== recorder coverage (last 1h) ===')
cur.execute("SELECT COUNT(DISTINCT sm.entity_id) AS n_entities, COUNT(*) AS n_rows FROM states s JOIN states_meta sm ON s.metadata_id=sm.metadata_id WHERE sm.entity_id LIKE '%brain4_%' AND s.last_updated_ts > UNIX_TIMESTAMP(NOW())-3600")
print(' ', cur.fetchone())

print()
print('=== top 10 most-recorded brain4 entities last 1h ===')
cur.execute("SELECT sm.entity_id, COUNT(*) AS rows FROM states s JOIN states_meta sm ON s.metadata_id=sm.metadata_id WHERE sm.entity_id LIKE '%brain4_%' AND s.last_updated_ts > UNIX_TIMESTAMP(NOW())-3600 GROUP BY sm.entity_id ORDER BY rows DESC LIMIT 10")
for r in cur.fetchall(): print(f'  {r["rows"]:5d}  {r["entity_id"]}')