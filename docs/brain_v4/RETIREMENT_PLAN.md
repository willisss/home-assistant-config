# Brain4 retirement plan: removing unused entities

Status: **wave 1 done 2026-12-06** (revised: 6 packages removed, 2 kept, see below). Wave 2 pending.

## How "unused" was decided

I traced dependencies outward from the three physical writers:

- `brain4_apply.yaml`, the only writer of the inverter mode and power
- `ev_charge_guard.yaml` and `ev_modulation_shadow.yaml` (EV current)
- `automations.yaml`

A package is **live** if any entity it defines is read, directly or through
another live package, by those writers. Everything else feeds no decision.

**Live (keep):** `brain4_apply`, `brain4_shadow` (the decision engine, despite
its name), `brain4_economics`, `brain4_load_shadow`, `brain4_sell_floor_shadow`,
`brain4_ranked_shadow`, `brain4_insurance_decision_shadow`, `ev_charge_guard`,
`ev_modulation_shadow`.

**Not Brain4, keep:** `fox_inverter_watchdog`, `fox_corrected_counters`,
`foxess_export_curtailment`. These are inverter health and metering, not
decisions.

## Wave 1: done 2026-12-06

Removed: `brain4_ledger`, `brain4_replacement_shadow`,
`brain4_replacement_v4_shadow`, `brain4_self_fund_shadow`,
`ev_reserve_recovery_shadow` and `brain4_shadow_scorecard`, with their engines,
the ledger JSON files, two ledger tiles on the Brain State & Performance
dashboard, and 10 registry leftovers. One restart. Brain4 stayed armed and in
Self Use, and the audit passes.

**Kept after the re-check:** `brain4_solar_sufficiency_shadow` and
`brain4_statistical_shadows`. `scripts/brain4_insurance_decision_shadow.py`
reads the solar-sufficiency sensor, and that in turn reads the
load-distribution shadow. Both are therefore on the live path through Python,
which the YAML-only trace missed. They are reassessed in wave 2.

Known leftover: `scripts/brain4_scope_audit.py` (an ad-hoc audit) still lists
the replacement sensors in its expectations. Update it if it's used again.

### Original wave-1 list (for reference)

| Package | What goes with it |
|---|---|
| `brain4_ledger.yaml` | `scripts/brain4_ledger.py`, `shell_command.brain4_ledger_tick`, `brain4_ledger*.json` |
| `brain4_replacement_shadow.yaml` | `scripts/brain4_replacement_shadow.py`, `brain4_replacement_engine.py` |
| `brain4_replacement_v4_shadow.yaml` | — |
| `brain4_self_fund_shadow.yaml` | — |
| `brain4_statistical_shadows.yaml` | `scripts/brain4_price_likelihood.py`, `brain4_load_distribution.py` |
| `brain4_solar_sufficiency_shadow.yaml` | `scripts/brain4_solar_sufficiency_shadow.py`, `brain4_solar_forecast_archive.py`, its shell_command |
| `ev_reserve_recovery_shadow.yaml` | `scripts/ev_reserve_recovery_shadow.py` |
| `brain4_shadow_scorecard.yaml` | `scripts/brain4_shadow_scorecard.py`. It only scores the shadows above, so it goes with them. |

Also, these entities have no consumers at all (not in logic, not on any
dashboard): `binary_sensor.brain4_ranked_shadow_in_sell`,
`sensor.brain4_self_fund_shadow`, `sensor.brain4_sell_gate2_shadow`,
`sensor.brain4_shadow_overnight_gap_kwh`, `sensor.brain4_shadow_scorecard`,
`sensor.brain4_weather_forecast_daily_snapshot`.

**Rich decides:**
- `brain4_daily_summary.yaml` and `brain4_taper_archive.yaml` are reporting and
  archives. They're on dashboards and feed no decision.
- The nightly CSV export (`shell_command.brain4_export_csv`).

## Wave 2: after Brain5 Phase 2 passes

Brain4's decision engine becomes fallback-only. Reassess `brain4_ranked_shadow`,
`brain4_insurance_decision_shadow` and `brain4_sell_floor_shadow`. They are
live today only because the Brain4 decision reads them. Keep whatever the
fallback path still needs.

## Procedure for each wave (one commit per package)

1. Re-run the reference search for every entity the package defines. Search
   all packages, `automations.yaml`, `scripts.yaml`, `templates.yaml`,
   `.storage/lovelace*`, `scripts/*.py`, `brain5/app/*.py` and Grafana. Stop
   if anything outside the wave refers to it.
2. Remove or replace any dashboard cards that use these entities.
3. Delete the package (and its scripts and data files) in one commit, then
   run the config check.
4. Restart HA (packages don't reload). Afterwards:
   - remove the leftover entities from the entity registry (Settings →
     Entities → "Not provided")
   - delete their `input_*` and counter helper state
5. Run `brain4_documentation_audit.py --write`, then update
   `HELPER_INVENTORY.md`, `BRAIN4_INTERFACE.md` and `CURRENT_STATE.md`.
6. Watch for 24 h:
   - `sensor.brain4_effective_desired_mode` keeps its usual reasons
   - no new template errors in the log
   - the apply count keeps rising as normal

**Rollback:** `git revert` the commit and restart. Recorder history for
removed entities stays in MariaDB until it's purged.
