#!/usr/bin/env python3
"""Append Solcast forecast curves to a permanent MariaDB archive.

Recorder retains state attributes for only about 30 days.  This script copies
the latest ``detailedForecast`` curves for today and tomorrow into a dedicated
table so forecast revision and forecast-vs-actual calibration can improve over
seasons.  Recorder tables are read-only; the only mutation is INSERT IGNORE into
this script's own table.

The archive is analytical only.  It has no Home Assistant token or service-call
path and cannot command Brain4, the inverter, or the EV.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from typing import Any


SECRETS = "/config/secrets.yaml"
SOLCAST_FILE = "/config/solcast_solar/solcast.json"
SOURCES = (
    "sensor.solcast_pv_forecast_forecast_today",
    "sensor.solcast_pv_forecast_forecast_tomorrow",
)
LOCAL_TZ = dt.timezone(dt.timedelta(hours=10))

DDL = """
CREATE TABLE IF NOT EXISTS brain4_solar_forecast_archive (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  snapshot_ts DATETIME NOT NULL,
  source_entity VARCHAR(96) NOT NULL,
  target_date DATE NOT NULL,
  slot_ts DATETIME NOT NULL,
  horizon_min INT NOT NULL,
  p10_kw DECIMAL(9,5) NOT NULL,
  p50_kw DECIMAL(9,5) NOT NULL,
  p90_kw DECIMAL(9,5) NOT NULL,
  KEY idx_solar_target (target_date, slot_ts),
  KEY idx_solar_snapshot (snapshot_ts),
  UNIQUE KEY uq_solar_snapshot_slot (snapshot_ts, source_entity, slot_ts)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""


def db_conn():
    import MySQLdb
    import yaml
    from urllib.parse import unquote, urlparse

    url = yaml.safe_load(open(SECRETS, encoding="utf-8")).get("recorder_db_url")
    if not url:
        raise RuntimeError("no recorder_db_url in secrets.yaml")
    url = re.sub(r"^mysql\+[a-z]+://", "mysql://", url)
    parsed = urlparse(url)
    return MySQLdb.connect(
        host=parsed.hostname,
        port=parsed.port or 3306,
        user=unquote(parsed.username or ""),
        passwd=unquote(parsed.password or ""),
        db=(parsed.path or "/").lstrip("/"),
    )


def load_solcast_file() -> tuple[float, list[dict[str, Any]]]:
    with open(SOLCAST_FILE, encoding="utf-8") as handle:
        payload = json.load(handle)
    updated = dt.datetime.fromisoformat(str(payload["last_updated"]))
    updated = updated if updated.tzinfo else updated.replace(tzinfo=dt.timezone.utc)
    forecasts: list[dict[str, Any]] = []
    for site in payload.get("siteinfo", {}).values():
        forecasts.extend(site.get("forecasts", []))
    return updated.timestamp(), forecasts


def utc_naive(value: dt.datetime) -> dt.datetime:
    if value.tzinfo is None:
        return value
    return value.astimezone(dt.timezone.utc).replace(tzinfo=None)


def build_rows(
    entity_id: str,
    snapshot_epoch: float,
    attributes: dict[str, Any],
) -> list[tuple[Any, ...]]:
    snapshot = dt.datetime.fromtimestamp(snapshot_epoch, dt.timezone.utc).replace(tzinfo=None)
    rows: list[tuple[Any, ...]] = []
    for slot in attributes.get("detailedForecast", []):
        raw_start = slot.get("period_start")
        if not raw_start:
            continue
        try:
            local_start = dt.datetime.fromisoformat(str(raw_start))
            slot_utc = utc_naive(local_start)
            p10 = float(slot.get("pv_estimate10"))
            p50 = float(slot.get("pv_estimate"))
            p90 = float(slot.get("pv_estimate90"))
        except (TypeError, ValueError):
            continue
        horizon_min = round((slot_utc - snapshot).total_seconds() / 60.0)
        rows.append(
            (
                snapshot,
                entity_id,
                local_start.astimezone(LOCAL_TZ).date(),
                slot_utc,
                horizon_min,
                max(p10, 0.0),
                max(p50, 0.0),
                max(p90, 0.0),
            )
        )
    return rows


def main() -> int:
    output: dict[str, Any] = {"table": "brain4_solar_forecast_archive"}
    try:
        connection = db_conn()
        cursor = connection.cursor()
        cursor.execute(DDL)
        snapshot_epoch, forecasts = load_solcast_file()
        current_local_date = dt.datetime.now(LOCAL_TZ).date()
        by_date: dict[dt.date, list[dict[str, Any]]] = {}
        for slot in forecasts:
            try:
                slot_date = dt.datetime.fromisoformat(str(slot["period_start"])).astimezone(
                    LOCAL_TZ
                ).date()
            except (KeyError, TypeError, ValueError):
                continue
            by_date.setdefault(slot_date, []).append(slot)

        rows: list[tuple[Any, ...]] = []
        source_counts: dict[str, int] = {}
        for offset, entity_id in enumerate(SOURCES):
            target_date = current_local_date + dt.timedelta(days=offset)
            attributes = {"detailedForecast": by_date.get(target_date, [])}
            source_rows = build_rows(entity_id, snapshot_epoch, attributes)
            rows.extend(source_rows)
            source_counts[entity_id] = len(source_rows)
        if rows:
            cursor.executemany(
                """INSERT IGNORE INTO brain4_solar_forecast_archive
                   (snapshot_ts, source_entity, target_date, slot_ts,
                    horizon_min, p10_kw, p50_kw, p90_kw)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                rows,
            )
        inserted = cursor.rowcount
        connection.commit()
        cursor.close()
        connection.close()
        output.update(candidate_rows=len(rows), inserted_rows=inserted, sources=source_counts, error=None)
    except Exception as exc:
        output.update(error=f"{type(exc).__name__}: {exc}")
    print(json.dumps(output, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
