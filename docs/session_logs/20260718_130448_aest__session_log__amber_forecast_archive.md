# Session Log — Amber forecast archive (MariaDB)

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` + HA REST + recorder DB + docker exec (core container)
3. **Scope:** permanently capture Amber's forward forecast for long-term forecast-vs-actual analysis.

---

## Why

The forward `forecasts` list is only in the recorder `states` table -> purges at
30 days. Forecast-vs-actual could never be studied past a rolling month.

## What

- New MariaDB table `amber_forecast_archive` in the **homeassistant** DB (recorder
  user has ALL PRIVILEGES there; only USAGE elsewhere, so a separate DB wasn't an
  option without root). Recorder purges only its own known tables by name, so this
  custom table is untouched and kept forever, and rides the normal MariaDB backup.
- `config/scripts/amber_forecast_archive.py`: reads the latest forecast snapshot
  from the recorder DB (reuses `recorder_db_url` — no token, no arg-passing),
  parses buy+sell curves, `INSERT IGNORE` into the table. `CREATE TABLE IF NOT
  EXISTS` self-bootstraps. UNIQUE(snapshot_ts,kind,slot_ts) = idempotent.
- `config/packages/amber_forecast_archive.yaml`: shell_command + automation
  `automation.amber_archive_forecast_curve_30_min` — every 30 min + at startup.
  30-min cadence aligns to Amber settlement so every slot gets a ~0-horizon
  "actual" capture. ~114 rows/snapshot, ~200 MB/year (trivial for the DB).

## Design choices

- **MariaDB not CSV** (Rich's call): it's where analysis already runs, it's
  backed up, no file sprawl. First built as CSV, then scrapped — `/config/amber_archive`
  removed.
- **NOT in recorder tables** (states/statistics) — those are exactly what purges.
- Zero decision impact: Brain4 reads nothing from this table.

## Validation

```
DDL auto-create OK
run 1: 114 candidate / 114 inserted   run 2 (same snapshot): 114 / 0  (idempotent)
via HA shell_command: {"returncode":0,"stdout":"archived: 114 ... 114 newly inserted"}
fresh Amber update (03:03 vs 03:00) captured 114 new rows -> table 228
check_config valid ; brain stable across reload_all (Self Use / write_gate True)
horizon coverage: 10 min .. 1440 min (24h), buy + sell
```

## Schema

`id, snapshot_ts, kind(buy|sell), slot_ts, horizon_min, predicted_price, actual_now`
Accuracy join: predicted_price @ horizon vs the horizon~0 row for the same slot_ts.

## Outcome

**PASS** — capturing every 30 min from now. By next summer this yields the
all-seasons forecast-accuracy dataset this month's 30-day window couldn't give.

## Next actions

- None required. Data accrues automatically.
- Optional future: a small view/sensor surfacing rolling forecast MAE by horizon.
