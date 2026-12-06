#!/usr/bin/env python3
"""
Amber forecast archiver -> MariaDB table `amber_forecast_archive`.

Captures the full forward buy+sell forecast curve each run so it survives the
recorder's 30-day states purge and builds a permanent, all-seasons dataset for
forecast-vs-actual analysis.

Runs in the HA core container (hourly, via automation -> shell_command). Reads
the latest forecast snapshot from the recorder DB and INSERTs it into a custom
table in the SAME homeassistant database. The recorder only purges its own known
tables (states/events/statistics/...), so this table is never touched by it, and
it rides along in the normal MariaDB backup.

Idempotent: a UNIQUE key on (snapshot_ts, kind, slot_ts) + INSERT IGNORE means a
double-fire or an unchanged forecast never duplicates rows.
"""
import sys, json, datetime, re

SECRETS = "/config/secrets.yaml"
SENSORS = {"buy": "sensor.amber_general_forecast", "sell": "sensor.amber_feed_in_forecast"}
ACTUALS = {"buy": "sensor.amber_general_price",    "sell": "sensor.amber_feed_in_price"}

DDL = """
CREATE TABLE IF NOT EXISTS amber_forecast_archive (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  snapshot_ts DATETIME NOT NULL,
  kind ENUM('buy','sell') NOT NULL,
  slot_ts DATETIME NOT NULL,
  horizon_min INT NOT NULL,
  predicted_price DECIMAL(9,5) NOT NULL,
  actual_now DECIMAL(9,5) NULL,
  KEY idx_slot (kind, slot_ts),
  KEY idx_snap (snapshot_ts),
  UNIQUE KEY uq_snap_slot (snapshot_ts, kind, slot_ts)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""

def db_conn():
    import yaml, MySQLdb
    from urllib.parse import urlparse, unquote
    url = yaml.safe_load(open(SECRETS)).get("recorder_db_url")
    if not url: sys.exit("no recorder_db_url in secrets.yaml")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    p = urlparse(url)
    return MySQLdb.connect(host=p.hostname, port=p.port or 3306,
                           user=unquote(p.username or ""), passwd=unquote(p.password or ""),
                           db=(p.path or "/").lstrip("/"))

def latest_attr(cur, entity):
    cur.execute("""SELECT s.last_updated_ts, sa.shared_attrs
                   FROM states s JOIN states_meta sm ON sm.metadata_id=s.metadata_id
                   JOIN state_attributes sa ON sa.attributes_id=s.attributes_id
                   WHERE sm.entity_id=%s ORDER BY s.last_updated_ts DESC LIMIT 1""", (entity,))
    r = cur.fetchone()
    return (r[0], json.loads(r[1])) if r else (None, None)

def latest_state(cur, entity):
    cur.execute("""SELECT s.state FROM states s JOIN states_meta sm ON sm.metadata_id=s.metadata_id
                   WHERE sm.entity_id=%s AND s.state NOT IN ('unknown','unavailable')
                   ORDER BY s.last_updated_ts DESC LIMIT 1""", (entity,))
    r = cur.fetchone()
    try: return float(r[0]) if r else None
    except: return None

def utc(ts):  # unix -> naive UTC datetime string for DATETIME column
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def main():
    db = db_conn(); cur = db.cursor()
    cur.execute(DDL)
    batch = []
    for kind, ent in SENSORS.items():
        made_ts, attrs = latest_attr(cur, ent)
        if not attrs: continue
        actual_now = latest_state(cur, ACTUALS[kind])
        snap = datetime.datetime.fromtimestamp(made_ts, datetime.timezone.utc)
        snap_s = snap.strftime("%Y-%m-%d %H:%M:%S")
        for f in attrs.get("forecasts", []):
            nd, pk = f.get("nem_date"), f.get("per_kwh")
            if nd is None or pk is None: continue
            try: slot = datetime.datetime.fromisoformat(nd)
            except: continue
            hz = round((slot - snap).total_seconds()/60)
            slot_s = slot.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            batch.append((snap_s, kind, slot_s, hz, pk, actual_now))
    if batch:
        cur.executemany("""INSERT IGNORE INTO amber_forecast_archive
            (snapshot_ts,kind,slot_ts,horizon_min,predicted_price,actual_now)
            VALUES (%s,%s,%s,%s,%s,%s)""", batch)
    db.commit()
    inserted = cur.rowcount
    cur.close(); db.close()
    print("archived: %d candidate rows, %d newly inserted" % (len(batch), inserted))

if __name__ == "__main__":
    main()
