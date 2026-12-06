## Brain4 daily performance summary — dashboard addition (2026-07-27)

**Goal:** expose the "how did the brain go today" breakdown Rich had been asking for verbally each day as a dashboard surface, so it's answerable at a glance without asking Claude.

**Scope:** fully observation-only. Zero changes to brain4_shadow.yaml / brain4_apply.yaml / any decision or actuation path.

### New files
- `config/scripts/brain4_daily_summary.py` — recorder-DB query script, same connection pattern as `amber_forecast_archive.py`. Recomputes "today" (local AEST calendar day, `>= CURDATE()`) fresh on every run:
  - `mode_changes_today`, `force_charge_count_today`, `force_discharge_count_today` — via self-join on `select.fox_work_mode`'s `old_state_id`
  - `price_gate_block_episodes_today` — counts ENTRIES into `sensor.brain4_reason` LIKE `BRIDGE_SHORT_BLOCKED_PRICE%` from a different prefix (not every 5-min re-tick while still blocked — verified against 5,536 historical rows matching the prefix, no false episode inflation)
  - `sell_episodes_today` — same pattern for `HARD_SELL`/`RANKED_SELL`/`SPIKE_SELL` prefixes
  - `buy_price_today` / `sell_price_today` — min/max/avg of `amber_general_price` / `amber_feed_in_price` today
  - Writes atomically to `/config/brain4_daily_summary.json`
- `config/packages/brain4_daily_summary.yaml`:
  - `shell_command.brain4_daily_summary_tick` runs the script, on a `time_pattern: /10` + `homeassistant: start` automation
  - `command_line` sensor `sensor.brain4_daily_summary` cats the JSON, same staleness-guard pattern as `sensor.brain4_ledger` (unavailable if `last_update` > 20 min old)
  - `template` sensor `sensor.brain4_solar_performance_today` = actual/forecast % (`fox_solar_energy_today` vs `solcast_pv_forecast_forecast_today`)
  - `input_number.brain4_errors_today` — incremented by an automation on `system_log_event` filtered to ERROR level + brain4/foxess/modbus in logger name or message; reset by a `time: "00:00:05"` automation
  - `input_datetime.brain4_last_restart` + `binary_sensor.brain4_restarted_today` (date-compares `last_restart` to today, self-resetting, no midnight automation needed) — set by an automation on `homeassistant: start`

### Bug caught during deploy (fixed before calling it done)
`input_datetime.brain4_last_restart` with no explicit `initial:` defaulted to **today's midnight** on first creation — coincidentally satisfying `binary_sensor.brain4_restarted_today`'s date-match and reading `on` despite no restart having occurred. Fixed by adding `initial: "2000-01-01 00:00:00"` (a deliberate past sentinel) and setting the live value to match via `input_datetime.set_datetime` (reload doesn't re-seed an existing entity's `initial:` — same documented trap as the tuning-knob `initial:` gotcha, confirmed again here). Verified `binary_sensor.brain4_restarted_today` now reads `off`.

### Deploy method — no restart required
Confirmed `shell_command`, `command_line`, `template`, `input_number`, `input_datetime`, and `automation` all expose a `<domain>.reload` service (checked live via `/api/services` first). Deployed by reload only — no `homeassistant.restart`, no downtime, no `initial:` exposure on the ~56 existing brain4 tuning-knob helpers. (`counter:` domain has no reload service — deliberately avoided it in this design, using `input_number` instead, specifically so this whole deploy could skip a restart.)

### Dashboard
Added a new lead section to the existing **Performance** view of `lovelace.brain_state_performance` (the one Rich already has in his sidebar) — "Today's summary" heading + a markdown card (mode changes, price-gate blocks, sell episodes, buy/sell price range, solar actual vs forecast) + two tiles (errors today, restarted today). Backed up the dashboard storage file first: `lovelace.brain_state_performance.bak_pre_daily_summary_20260727_0737`.

### Verification
- Script dry-run inside the HA core container against live recorder DB: sane output.
- Cross-checked buy-price max (0.44 at 06:50 27 Jul) against a direct SQL query — genuine, not a script bug (an earlier throwaway verification query had a `sm.metadata_id=sm.metadata_id` self-join typo giving garbage; the deployed script's own join was correct throughout).
- Confirmed `BRIDGE_SHORT_BLOCKED_PRICE%` / sell-prefix patterns don't collide with other reason strings (`SELF_USE`, `SOLAR_SPILL`, `EV_*`).
- Triggered `shell_command.brain4_daily_summary_tick` via the actual HA service call (not just the standalone script) and confirmed `sensor.brain4_daily_summary`'s `last_update` advanced — full pipeline proven end-to-end, not just script-level.
- All 6 new entities present and returning sane values; zero errors in `docker logs` referencing the new automations/helpers.

### Not done / open
- Repo sync-down + commit still pending (do next).
- No historical backfill — `sensor.brain4_daily_summary` only reflects today onward; can't retroactively show "yesterday's" breakdown through this sensor (would need a rollover/archive step if that's ever wanted).
