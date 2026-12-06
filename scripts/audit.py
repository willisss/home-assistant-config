import MySQLdb, MySQLdb.cursors, yaml, json
s = yaml.safe_load(open('/config/secrets.yaml').read())
c = MySQLdb.connect(host='core-mariadb', user='homeassistant', passwd=s['brain4_recorder_db_password'], db='homeassistant', cursorclass=MySQLdb.cursors.DictCursor)
cur = c.cursor()
cur.execute("SELECT et.event_type, COUNT(*) AS n FROM events e JOIN event_types et ON e.event_type_id=et.event_type_id WHERE et.event_type LIKE 'brain4_%' AND e.time_fired_ts > UNIX_TIMESTAMP(NOW())-7200 GROUP BY et.event_type")
for r in cur.fetchall(): print('event:', r)
cur.execute("SELECT ed.shared_data FROM events e JOIN event_types et ON e.event_type_id=et.event_type_id JOIN event_data ed ON e.data_id=ed.data_id WHERE et.event_type='brain4_decision_log' ORDER BY e.time_fired_ts DESC LIMIT 1")
row = cur.fetchone()
if row:
    d = json.loads(row['shared_data'])
    print('decision_log keys:', sorted(d.keys()))
cur.execute("SELECT ed.shared_data FROM events e JOIN event_types et ON e.event_type_id=et.event_type_id JOIN event_data ed ON e.data_id=ed.data_id WHERE et.event_type='brain4_forecast_snapshot' ORDER BY e.time_fired_ts DESC LIMIT 1")
row = cur.fetchone()
if row:
    d = json.loads(row['shared_data'])
    print('forecast_snapshot keys:', sorted(d.keys()))