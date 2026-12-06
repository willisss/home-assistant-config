# Session log — Brain4 unaudited mode transitions and work-mode flip storms: investigation and fix, 18 Nov 2026

- **Timestamp:** 2026-11-18 14:30 AEST (live reads 13:52–14:25 AEST)
- **AI-WRITE-SYNC:** kestrel-quartz-lantern-3817 (previous observed: driftwood-plover-ledger-6143)
- **Work Items:** Azure Boards Task #509 (child of Story #479); Task #512 (child of Feature #478) for the export-limit finding. Requested by Rich
- **Host/context:** Claude Code on Rich's Mac; live reads over `ssh ha` (Core REST
  states/history/logbook, Supervisor app info/logs, read-only MariaDB recorder queries)
- **Scope:** Rich asked for a Brain4/v5 status check, then asked to investigate the
  shadow scorecard's `unaudited_mode_transitions` "just in case", then said "fix what
  u found, then investigate the next thing". Part 1 (read-only investigation) is
  below; Part 2 is the production fix deployed at 17:19 AEST; Part 3 is the
  export-limit investigation (read-only).

## Actions performed

- Read Brain4, scorecard and v5 app status; scorecard `attention` with
  `attention_reasons = ['unaudited_mode_transitions']`.
- Pulled sub-second history and logbook context for 17 Nov 17:59–18:05 and
  18 Nov 13:34–13:42 AEST.
- Queried 30 days of recorder states for `sensor.brain4_effective_desired_mode`,
  `select.fox_work_mode`, `counter.brain4_apply_count`, `input_text.brain4_last_action`,
  then the 30 Oct and 4 Nov storm windows with `sensor.brain4_reason`.
- Diffed live `/config/packages/brain4_apply.yaml` and `brain4_shadow.yaml` against
  the repo: both identical.

## Findings

### F1 — Work-mode flip storms (root cause found; severity: medium)

- 30 Oct 13:10:47–13:12:00: 446 `select.fox_work_mode` writes (Force Charge/Self
  Use) in 73 s. 4 Nov 16:50:45–16:51:00: 161 writes in 15 s. Previously noted as
  "cause not diagnosed" in the 14 Nov Brain4/Brain5 analysis log.
- In both, `sensor.brain4_reason` alternated between `EV_PROTECT_GRID_FEED` and
  `EV_DRAWING_FILL_TOO_DEAR` with the EV drawing, SoC 98–99% and buy price above
  the 6c aggressive limit (6.8c and 19.9c).
- Mechanism (`brain4_shadow.yaml`, decision and reason templates):
  `soc_charge_cutoff = 99.5 if current_mode == 'Force Charge' else 98` and
  `ev_fill_ok = buy_now <= buy_aggressive or soc >= soc_charge_cutoff`.
  This hysteresis is inverted for a `>=` *entry* test: in Self Use, SoC 98 passes
  (enter Force Charge); once `select.fox_work_mode` reads Force Charge the bar
  becomes 99.5, SoC 98 fails (back to Self Use), and so on. The decision reads
  the inverter's own mode, so each write re-renders it: a closed loop.
- Amplifier (`brain4_apply.yaml`, `mode: restart`): `select.select_option` runs
  before `input_datetime.brain4_last_mode_change` is written. Each decision change
  restarts the run after the write but before the timestamp, so the 5-minute
  anti-chatter cooldown never engages. The storm ends only when one run
  finishes (the minute tick at 13:12:00 and 16:51:00), which records the
  timestamp and arms the cooldown.
- The same `soc >= cutoff` start condition is in the reason template; the
  `soc < precharge_soc_cutoff` uses are correct (continue-to-99.5 hysteresis).
- Recurrence conditions: EV charging + SoC 98.0–99.4% + buy > 6c. Likely more
  common in summer. No evidence of harm, but hundreds of Modbus mode writes per
  minute are undesirable; whether the inverter persists work mode to
  non-volatile memory is unknown.

### F2 — Same-second decision reversals reach the inverter unaudited (severity: low)

- 17 Nov 18:00:00.31: sell gate 2 flipped `would_sell`, effective mode went
  Force Discharge and back to Self Use 20 ms later (ranked-sell window losing
  the slot at the price roll). The apply run wrote Force Discharge and was
  restarted before its audit writes; Modbus reported the mode at 18:00:24 with
  no HA context. The Self Use run saw the stale select and did nothing. Desired
  returned to Force Discharge at 18:00:39, so 18:00:39–18:03:24 was intended;
  about 15 s was unintended. Export ~9.7 kW until the floor exit at 18:03:44
  (SoC 51→49%). Net effect is a small, mostly intended sale.
- 18 Nov 13:35:00.30: `bridge_status` SURPLUS→COVERED made the ranked-buy branch
  true for 75 ms before the EV guard reasserted Self Use. Apply wrote Force
  Charge (no audit), then the AB#481 exit debounce wrote Self Use at 13:35:20.
  No charging occurred. Side effect: the 13:35:20 timestamp blocked the next
  genuine ranked-buy request (13:35:40) for 5 min by cooldown (5 cooldown blocks).
- AB#481's debounce only covers exits from forced modes; entries are applied on
  the first render.

### F3 — `Back-up` readings are an integration/inverter reporting artifact (severity: low)

- 18 `Back-up` and 10 `unknown` readings in 30 days. Typical pattern: one 30 s
  `foxess_modbus` poll reading `Back-up` 5–10 s after a write to Self Use, then
  Self Use. HA never wrote Back-up (no context).
- 13:35:25 today: battery kept discharging ~0.95 kW to serve load during the
  "Back-up" poll, consistent with Self Use actually running.
- Effect: inflates the scorecard's unaudited-transition count; apply would see
  `current = Back-up` and could re-write Self Use on the next tick (harmless).

### Side observation (not investigated)

- `sensor.fox_feed_in` read ~9.7 kW during the 17 Nov discharge. The 16 Nov v5
  replay assumed a 5 kW export cap; worth confirming which is right.

## Recommendations (Part 1; 1-4 implemented in Part 2)

1. Fix the EV-protect hysteresis direction in both templates, e.g.
   `full_cutoff = 97 if current_mode == 'Force Charge' else 98` with
   `soc >= full_cutoff` (stay in Force Charge once entered until SoC falls back).
2. In apply, write `input_datetime.brain4_last_mode_change` (and the audit
   fields) immediately before `select.select_option`, so a restart cannot skip
   the cooldown anchor.
3. Consider a short entry debounce (5–10 s) for non-safety entries into forced
   modes, mirroring the AB#481 exit debounce.
4. Have the scorecard ignore single-poll `Back-up`/`unknown` readings.

## Part 2 — Production fix (deployed 17:19 AEST)

- **Owner:** Brain4 apply (single writer of `select.fox_work_mode`), unchanged.
- **Affected entities:** `sensor.brain4_decision`, `sensor.brain4_reason`,
  `automation.brain4_apply_foxess_mode`, `sensor.brain4_shadow_scorecard`.
- **Changes:**
  1. `ev_fill_ok` now uses its own `ev_full_cutoff = 97 if current_mode == 'Force Charge' else 98`
     (enter at 98, hold until below 97). `soc_charge_cutoff` is unchanged for its
     correct `soc <` uses. Applied identically in the decision and reason templates.
  2. Apply writes `brain4_last_mode_change`, `apply_count`, `last_action`,
     `last_reason`, `last_action_at` **before** `select.select_option`.
  3. Apply waits 5 s before a non-safety entry into Force Charge, Force Discharge
     or Feed-in First and stops if the effective desired mode has changed. Safety
     returns are not delayed.
  4. Scorecard drops `Back-up`/unknown/unavailable readings lasting ≤ 45 s before
     counting transitions and reports them as `mode_reporting_glitches`.
- **Pre-deploy validation:** live == repo for all four files; Ruby YAML parse OK;
  scorecard unit tests 11/11 pass (one new); new decision/reason templates
  rendered through `/api/template` against live state and matched live output
  (`Force Discharge` / `RANKED_SELL rank=7`).
- **Deploy:** backups made, files copied (sha256 matched), `check_config` valid,
  `template.reload`, `automation.reload`, `command_line.reload`. No Core restart.
- **Post-deploy evidence:** 17:21:00 minute tick → entry debounce → 17:21:05.406
  `last_mode_change` written, 17:21:05.660 inverter Force Discharge (anchor now
  precedes the write). Scorecard ran without error: `mode_reporting_glitches = 3`.
- **Deploy side effect (self-inflicted, minor):** `template.reload` made
  `sensor.brain4_data_fresh` briefly unavailable; apply correctly made a stale-data
  safety return to Self Use at 17:19:59.159 (bypasses cooldown). The inverter left
  Force Discharge for ~40 s (≈0.1 kWh export, a few cents) until the minute tick
  restored it. Lesson: reload Brain4 templates while the inverter is in Self Use
  where possible. The same reload made the presence model re-issue
  `switch.turn_off` for garage lights that were already off (no visible effect).
- **Rollback:** copy each `.bak_pre_509_20261118_171944` back over its live file,
  then reload template, automation and command_line.

### F3 refined — where Back-up and Feed-in First readings come from

`foxess_modbus` 1.16.0 implements Force Charge/Discharge with the inverter's
remote-control registers and writes a fallback work mode underneath: `Back-up`
under Force Charge and `Feed-in First` under Force Discharge
(`remote_control_manager.py` `_update_charge`/`_update_discharge`). When Brain4
leaves a forced mode, the select reads the underlying register until the next
poll, so one 30 s `Back-up` or `Feed-in First` reading follows. They are
artifacts, not writes.

## Part 3 — Export limit (read-only; Task 512)

- Inverter: FoxESS KH9.9 (single-phase). `number.fox_export_power_limit` = 30000 W
  (the curtailment owner's normal value), so nothing caps export.
- Grid CT read 9.61 kW of export at 17:25 during Force Discharge. In 30 days: 5 days,
  66 min and 4.6 kWh above 5 kW, max 9.76 kW. All from Force Discharge since
  12 Nov; solar alone never exceeded 5 kW.
- The v5 app models `export_kw: 5.0`; `input_number.fox_export_limit` = 5000 W
  appears unused.
- Needs Rich: the export limit in the Energex connection approval. Then cap
  discharge (or set the curtailment normal limit) or correct v5. No change made.

## Files touched

- Local and remote (`/config/...`):
  - `packages/brain4_shadow.yaml` (decision + reason templates: `ev_full_cutoff`)
  - `packages/brain4_apply.yaml` (5 s entry debounce; audit/cooldown anchor before `select_option`)
  - `packages/brain4_shadow_scorecard.yaml` (`mode_reporting_glitches` attribute)
  - `scripts/brain4_shadow_scorecard.py` (`drop_reporting_glitches`)
  - `docs/session_logs/20261118_143000_aest__session_log__brain4_mode_flap_investigation_509.md`
- Local only: `docs/brain_v4/Ground-Up-Model/tests/test_brain4_shadow_scorecard.py` (new test)
- Live backups: `<file>.bak_pre_509_20261118_171944` beside each of the four live files.
- Azure Boards: Tasks 509 and 512 created and updated.

## Validation evidence

- Before the fix, live and repo `brain4_apply.yaml` and `brain4_shadow.yaml` were identical; after deploy, live == repo by sha256.
- Storm reasons and timestamps from recorder; 13:35 and 18:00 sequences from
  Core history with millisecond timestamps and logbook contexts.

## Outcome

PASS_WITH_NOTES. Flip-storm root cause fixed and deployed; one brief self-inflicted
Force Discharge interruption at deploy; export-limit question open for Rich.

## Next actions

- Watch the next EV-charging afternoon with SoC ≥ 98% for a stable Force Charge
  (no storm), and the scorecard's `mode_unaudited_transitions` over 24 h.
- Rich: confirm the approved export limit (Task 512).
- PR this branch to Azure Repos `main` (stacked on the unmerged AB#486/481 work).
