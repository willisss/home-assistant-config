#!/usr/bin/env python3
"""Export today's brain4_decision_log events from MariaDB to CSV.

Place at /config/scripts/brain4_export_csv.py.
Reads credentials from /config/secrets.yaml (NEVER hard-code them).
Exits non-zero on any failure so shell_command surfaces the error.

Uses `MySQLdb` (mysqlclient) which is the recorder's installed driver
in HA Core's container, so no extra pip install is needed.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    import yaml  # PyYAML ships with HA Core
except ImportError:
    print("PyYAML not available; aborting", file=sys.stderr)
    sys.exit(2)

try:
    import MySQLdb  # provided by `mysqlclient` (recorder's driver)
    import MySQLdb.cursors
except ImportError:
    print(
        "mysqlclient (MySQLdb) not available in HA Core's Python env. "
        "Recorder normally provides it; check container.",
        file=sys.stderr,
    )
    sys.exit(2)

SECRETS_PATH = Path("/config/secrets.yaml")
OUTPUT_DIR = Path("/config/brain4_logs")
RETENTION_DAYS = 60
EVENT_TYPE = "brain4_decision_log"


def load_secrets() -> dict:
    if not SECRETS_PATH.exists():
        print(f"secrets.yaml not found at {SECRETS_PATH}", file=sys.stderr)
        sys.exit(2)
    data = yaml.safe_load(SECRETS_PATH.read_text()) or {}
    required = [
        "brain4_recorder_db_host",
        "brain4_recorder_db_user",
        "brain4_recorder_db_password",
        "brain4_recorder_db_name",
    ]
    missing = [k for k in required if k not in data]
    if missing:
        print(f"secrets.yaml missing keys: {missing}", file=sys.stderr)
        sys.exit(2)
    return {k: data[k] for k in required}


def detect_schema(cur) -> str:
    """Return 'split' (HA >= 2023.4 split-events), 'legacy', or raise."""
    cur.execute("SHOW TABLES LIKE 'event_data'")
    has_event_data = cur.fetchone() is not None
    cur.execute("SHOW TABLES LIKE 'event_types'")
    has_event_types = cur.fetchone() is not None
    if has_event_data and has_event_types:
        return "split"
    cur.execute("SHOW COLUMNS FROM events LIKE 'event_data'")
    if cur.fetchone():
        return "legacy"
    raise RuntimeError("Unrecognised recorder schema (no event_data table or column).")


def fetch_rows(cur, schema: str, day: str) -> list:
    if schema == "split":
        cur.execute(
            """
            SELECT ed.shared_data AS data, e.time_fired_ts AS ts
            FROM events e
            INNER JOIN event_types et ON e.event_type_id = et.event_type_id
            INNER JOIN event_data ed  ON e.data_id      = ed.data_id
            WHERE et.event_type = %s
              AND DATE(FROM_UNIXTIME(e.time_fired_ts)) = %s
            ORDER BY e.time_fired_ts
            """,
            (EVENT_TYPE, day),
        )
    else:
        cur.execute(
            """
            SELECT event_data AS data, time_fired_ts AS ts
            FROM events
            WHERE event_type = %s
              AND DATE(FROM_UNIXTIME(time_fired_ts)) = %s
            ORDER BY time_fired_ts
            """,
            (EVENT_TYPE, day),
        )
    rows = []
    for r in cur.fetchall():
        if not r["data"]:
            continue
        try:
            payload = json.loads(r["data"])
        except (TypeError, ValueError):
            continue
        payload["time_fired"] = r["ts"]
        rows.append(payload)
    return rows


def write_csv(rows: list, outfile: Path) -> int:
    if not rows:
        return 0
    keys = {"time_fired"}
    for row in rows:
        keys.update(row.keys())
    fieldnames = ["time_fired"] + sorted(k for k in keys if k != "time_fired")
    with outfile.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def enforce_retention(directory: Path, days: int) -> int:
    cutoff = datetime.now() - timedelta(days=days)
    removed = 0
    for path in directory.glob("brain4_*.csv"):
        if datetime.fromtimestamp(path.stat().st_mtime) < cutoff:
            try:
                path.unlink()
                removed += 1
            except OSError:
                pass
    return removed


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    secrets = load_secrets()
    today = date.today().isoformat()
    outfile = OUTPUT_DIR / f"brain4_{today}.csv"

    conn = None
    try:
        conn = MySQLdb.connect(
            host=secrets["brain4_recorder_db_host"],
            user=secrets["brain4_recorder_db_user"],
            passwd=secrets["brain4_recorder_db_password"],
            db=secrets["brain4_recorder_db_name"],
            charset="utf8",
            cursorclass=MySQLdb.cursors.DictCursor,
        )
        cur = conn.cursor()
        schema = detect_schema(cur)
        rows = fetch_rows(cur, schema, today)
        n = write_csv(rows, outfile)
        cleared = enforce_retention(OUTPUT_DIR, RETENTION_DAYS)
        print(
            f"brain4_export_csv: schema={schema} day={today} "
            f"rows={n} file={outfile} retention_removed={cleared}"
        )
        return 0
    except MySQLdb.MySQLError as exc:
        print(f"brain4_export_csv: MariaDB error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"brain4_export_csv: unexpected error: {exc}", file=sys.stderr)
        return 1
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass


if __name__ == "__main__":
    sys.exit(main())
