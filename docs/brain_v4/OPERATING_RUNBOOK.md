# Brain4 Operating Runbook

Canonical current state: `docs/brain_v4/CURRENT_STATE.md`.
Canonical interface contract: `docs/brain_v4/BRAIN4_INTERFACE.md`.
Last reviewed: 2026-07-24 17:30 AEST.

## Startup
1. Run the Session Sync Checklist (`docs/SESSION_SYNC_CHECKLIST.md`).
2. Stop on any failure per the checklist failure policy.
3. Do not make Home Assistant runtime changes until the checklist passes.
4. **Re-sync before trusting any doc**: `scripts/sync-ha-down.sh`. The live host
   is the source of truth; docs drift.
5. Run `python3 config/scripts/brain4_documentation_audit.py`. Stop if helper
   coverage, exact entity references, physical writer ownership or canonical /
   mirror parity fails.

## Normal change flow
1. Run the documentation audit above and capture a baseline for the surfaces
   you're touching. Prefer:
   - the **recorder DB** (best tool — see Diagnostics below)
   - `/config/brain4_logs/brain4_YYYY-MM-DD.csv` (per-decision CSV, nightly)
   - `sensor.brain4_shadow_snapshot`, `sensor.solcast_detail_snapshot_today` /
     `_tomorrow`
   - (v2 is fully **deleted** as of 2026-07-17 — `arbitrage_brain_v2_snapshot`
     and the other 48 v2 entities no longer exist. See CURRENT_STATE §3.1.)
2. Search every consumer before changing an entity, helper, output or formula:
   packages, `automations.yaml`, scripts, scenes, dashboards, config-entry data
   and options, groups, Node-RED/AppDaemon/Pyscript and external consumers.
   Record the result in the session log.
3. Back up the file or config entry you're changing. For YAML use
   `sudo cp X X.bak_pre_<scope>_<date>`. For config-flow entries, use the
   supported Home Assistant API/UI and preserve a pre-change export/backup.
4. Make the smallest safe change. Live control logic belongs in a
   version-controlled package under `/config/packages/`. Native config-flow
   helpers are allowed where they are the Home Assistant best-practice
   primitive, but must be created/edited through the config-entry API/UI,
   documented in `BRAIN4_INTERFACE.md`, and never changed by direct `.storage`
   editing.
5. Update the curated function/input/output contract in
   `BRAIN4_INTERFACE.md`. Update `HELPER_INVENTORY.md` for every helper
   definition, owner, default, range, role or removal.
6. If entity references changed, run:
   `python3 config/scripts/brain4_documentation_audit.py --write`.
   Review the generated delta; generation does not replace semantic review.
7. Validate: `POST /api/config/core/check_config` → must be `valid`.
8. Reload the narrowest domain that works (`template.reload`,
   `automation.reload`, `input_number.reload`). Avoid full restarts.
9. Re-read the affected sensors and confirm their documented valid/invalid
   states, failure direction and physical outputs. Sweep the log for errors.
10. Re-run `brain4_documentation_audit.py` without `--write`. Confirm the live
    registry still has the expected 61 mutable `brain4_*` helpers unless this
    change intentionally updates that count.
11. Keep every enforced file in `docs/` and `config/docs/` byte-identical.
    Sync deliberately, re-run the audit, write exactly one remote session log,
    then commit.

## Documentation and interface maintenance

The documentation is part of the control system. A change is not complete when
the YAML merely loads.

- `CURRENT_STATE.md` owns current posture, settings and known defects.
- `BRAIN4_INTERFACE.md` owns function topology, inputs, outputs, side effects,
  authority boundaries and failure direction.
- `HELPER_INVENTORY.md` owns all mutable `brain4_*` helpers.
- Component design docs own detailed formulas, evidence and promotion gates.
- The session log owns what changed this time, validation evidence and rollback.

`config/scripts/brain4_documentation_audit.py` enforces:

1. the active helper table exactly matches helper definitions in active
   `brain4*.yaml` packages;
2. the generated exact-entity appendix matches active packages, supporting
   engines, selected EV automations and the explicit config-flow voltage list;
3. physical inverter, EV and export-limit targets retain their expected sole
   writer; and
4. current canonical and live-mirror documentation files are byte-identical
   when run from the repository.

When adding a config-flow-only entity, update the script's explicit
`CONFIG_FLOW_ENTITIES` set and the curated interface contract in the same
change. When adding a physical output, update `PHYSICAL_WRITERS` only after
consumer and single-writer review. A passing audit cannot prove that a formula
or fallback is economically/safely correct; scenario rendering and live
verification are still required.

On the Home Assistant host, run the read-only subset as:

```bash
python3 /config/scripts/brain4_documentation_audit.py
```

On the repository, the same command additionally checks canonical/mirror
parity. Use `--write` only in the repository, review the diff, then deploy.

## Logging rules
- Canonical remote log path: `/config/docs/session_logs/`
- Filename: `YYYYMMDD_HHMMSS_aest__session_log__<scope>.md`
- Timestamp: `ssh ha "TZ='Australia/Brisbane' date '+%Y%m%d_%H%M%S'"`
- `/config` is root-owned → write with `sudo tee`.
- For Brain4/EV changes include: changed functions, input/output/entity delta,
  consumer-search result, physical-writer result, config validation, live
  evidence, documentation-audit result and rollback path.

## Repository hygiene

- Live pre-change backups (`config/**/*.bak*` and `config/**/*.tgz`) remain on
  the HA host and in the local live-config mirror for recovery, but are ignored
  by Git. Do not stage them as source files.
- Newly generated `config/brain4_logs/*.csv` files are runtime evidence and are
  ignored. Previously committed historical CSVs are unchanged.
- `config/brain4_ranked_state.json*` is ranked-engine persistence/lock state and
  is ignored at repository level so a live sync cannot remove the rule.
- `config/zigbee2mqtt/coordinator_backup.json` is generated coordinator/network
  state whose counters change during normal operation. It must remain present
  on HA but is deliberately untracked and ignored.
- These files are intentionally not added to `.ha-sync-excludes`: sync keeps a
  faithful local recovery mirror, while the repository-level `.gitignore`
  prevents normal live churn from dirtying the worktree.

## Diagnostics (hard-won)

**Recorder MariaDB — the highest-value tool.**
```
ssh ha 'PW=$(sed -n "s/^brain4_recorder_db_password: *//p" /config/secrets.yaml | tr -d "\"" ); \
  MYSQL_PWD="$PW" mysql -h core-mariadb -u homeassistant homeassistant -e "SQL"'
```
- Statistics back to Nov 2025; `states` ~30 days.
- **Server timezone is AEST.** `FROM_UNIXTIME()` already returns AEST — do
  **not** apply `CONVERT_TZ(…, '+00:00', '+10:00')` or every hour/day label
  shifts by 10h. (This produced a wrong analysis once.)

**HA API is HTTPS with a self-signed cert** — `curl -sk https://homeassistant:8123/...`.
Plain HTTP returns an empty reply.

**Writing config**: SSH user is `hassio` with passwordless `sudo`; `/config` is
root-owned. Use `cat local | ssh ha "sudo tee /config/..."`.

## EV amperage-only control (live E5/E6)

The live EV actuator is `number.eva_charge_current`, with a hard **12 A** ceiling
in both the promoted control law and automation `1778531474733`.
`switch.eva_charge` is retired: never use it to start, stop, or verify charging.

Normal inspection set:

- `sensor.ev_shadow_target_amps` and its `branch` attribute — live law target
  (historic entity name retained)
- `sensor.ev_effective_charge_current` — fail-closed, 0–12 A actuator target
- `binary_sensor.ev_plugged_fused` and `binary_sensor.teslamate_running` — both
  must be on before the writer acts
- `number.eva_charge_current` — Tesla requested-current setpoint
- `sensor.eva_teslamate_charger_actual_current`,
  `sensor.eva_teslamate_charger_power`,
  `sensor.eva_teslamate_charger_voltage`, `sensor.fox_rvolt`, and
  `sensor.fox_load_power` — physical verification
- `sensor.ev_circuit_voltage_drop_shadow` and
  `binary_sensor.ev_voltage_sag_shadow` — read-only voltage evidence; no active
  charge sample is `unknown`/`unavailable`, not healthy

An unplugged/away Tesla may show a latent 16 A requested-current value because
the car renegotiates on unplug. This is not active draw, and the automation
deliberately does not wake or command an away car. On the next home plug event,
confirm the writer clamps that value to the live 0–12 A target. Until the new
dedicated circuit is commissioned, any value above 12 A is a fault.

Conservative pause:

1. Turn `input_boolean.ev_smart_charging_enabled` off while the car is plugged
   in. The control law becomes 0 A and the writer applies it.
2. Confirm TeslaMate actual current and charger power fall to zero.
3. If the automation path does not respond, directly set
   `number.eva_charge_current` to 0 A and investigate the Tesla Fleet warning log.
4. Re-enable smart charging only when the intended branch and target are known.

Do not run a positive-current test against the old circuit merely to prove the
automation. The first natural home plug-in is the supervised canary: inspect
TeslaMate actual current and Fox voltage/load, and stop at 0 A if the car reports
another PCS/BMS voltage-drop alert.

During that canary, treat either shadow branch as an investigation trigger:

- charger voltage below 210 V (`binary_sensor.ev_low_supply_voltage_shadow`);
- Fox-to-car drop above 10 V
  (`binary_sensor.ev_circuit_voltage_drop_high_shadow`).

These are observation thresholds, not electrical protection settings and not an
automatic derate. Preserve the raw values and timestamps before changing current.

**Laundry interlock (live 2026-07-24):** every positive branch now consumes
`sensor.ev_laundry_circuit_status`. `Idle` permits up to 12 A, `Active` de-rates
to `input_number.ev_low_charge_current` (normally 6 A), and `Heavy` or an invalid
state yields 0 A. This gate precedes reserve/trip overrides. Until the dedicated
circuit is documented as commissioned, any positive target during `Heavy` or
above 6 A during `Active` is a fault: set 0 A and roll back/investigate.

**EV expected top-up compatibility path.**
`sensor.ev_smart_expected_topup_kwh` is package-owned in
`ev_charge_guard.yaml`. Its state must depend only on fused/current EV facts:
SoC, policy target, reserve, capacity and range buffer. Never read
`input_number.arb_ev_expected_kwh_today` into its state—the latter is a
machine-owned compatibility register, written one-way by automation
`1778457788438`. The compatibility value may appear as a diagnostic attribute,
but it must not be a floor.

Normal checks:

- canonical entity has `config_entry_id: null`, unique ID
  `ev_smart_expected_topup_kwh_pkg`, and no `_2` sibling;
- `feedback_input_used: false`;
- at normal range, required kWh trends to zero as SoC reaches the current target;
- `input_number.arb_ev_expected_kwh_today` and
  `sensor.arb_ev_forecast_kwh` converge to the canonical value while smart
  charging is enabled;
- disabling smart charging clears the compatibility register to zero but does
  not change the canonical physical requirement; and
- Brain4 still caps every EV reservation by plug validity and physical
  target headroom.

For migration or rollback, first verify FoxESS `Self Use`, select Brain4 `Hold`,
disable EV smart charging and verify measured 0 A/0 kW. Back up the package,
automation file, `core.config_entries` and `core.entity_registry`; remove a UI
template helper only through the HA config-entry API; reload `template` then
`automation`; verify the exact entity ID; restore EV smart charging and finally
Brain4 `Auto`.

**Brain4.1 ledger replay — read-only historical validation.** From the repo root:
```
python3 scripts/brain4_ledger_replay.py --days 30
```
The harness accepts only SELECT/CTE SQL, reads Recorder through SSH, imports the
version-controlled `config/scripts/brain4_ledger.py`, and writes reports under a
local temporary directory unless `--output-dir` is supplied. It must never write
or replace `/config/brain4_ledger.json`. Always require the golden-period benchmark
to pass before trusting the historical result.

**Statistical shadows.** Design, model boundaries, first live evidence and
promotion gates are in `docs/brain_v4/statistical-shadow-design.md`. Their
standing consumer grep may allow only `brain4_statistical_shadows`,
`brain4_solar_sufficiency_shadow` and `brain4_shadow_scorecard`. The latter two
are read-only analytical consumers; any automation, Brain4 decision or EV
consumer is a stop.

**Solar-sufficiency shadow.** Design, archive schema, first live evidence,
future-Brain interface and promotion metrics are in
`docs/brain_v4/solar-sufficiency-shadow-design.md`. Inspect
`sensor.brain4_solar_sufficiency_shadow`,
`sensor.brain4_midday_insurance_shadow`, and
`automation.brain4_shadow_archive_solcast_curve_30_min`. Archive health must
advance by distinct snapshots/target days; one snapshot deliberately gives no
revision adjustment. The permitted path is the SELECT-only insurance engine and
scorecard; only the separately gated insurance-canary request may carry the
result into Brain4. No automation or actuator may consume the raw source. To
deploy/rollback this package
without a restart, validate and reload `shell_command`, `command_line`,
`template`, then `automation`.

During daylight, also require `daylight_end_at` and `daylight_end_source` to be
present. Recorder can omit `sun.sun.next_setting` even while retaining
`above_horizon`; `solcast_last_positive_slot` is the expected isolated fallback.
An unchanged pre-dawn timestamp after sunrise means the command-line engine may
be erroring—run it directly and inspect `error` rather than trusting the stale
displayed percentage.

**Insurance-decision guarded canary (live 2026-07-24).** Inspect
`sensor.brain4_insurance_decision_shadow`,
`binary_sensor.brain4_insurance_canary_charge_request`, and
`docs/brain_v4/insurance-decision-shadow-design.md`. Check `inputs_healthy`,
`latched`, `latch_transition`, consecutive entry/release counts,
`proposed_grid_kwh`, `planned_grid_kwh`, `proposed_target_soc_pct`,
`selected_slots`, `next_charge_start`, and `would_charge_now`. Its latch is
restored from Recorder only within the same Brisbane `decision_date`. An
`invalid_hold` state preserves history but cannot request charging. The Python
engine remains SELECT-only and the package contains no automation/action.
Brain4 may consume only the fail-closed request binary, never the raw source.

Required canary values:

- enable: `input_boolean.brain4_insurance_canary_enabled`;
- hard price ceiling: 0.03 $/kWh;
- hard SoC ceiling: 55%, with the lower model target winning;
- exact-ranked freshness binary on and engine `status: ok`;
- TeslaMate on before expecting the EV writer to act; and
- laundry `Idle` for 12 A, `Active` for 6 A, `Heavy`/invalid for 0 A.

The 55% value caps only the insurance request. If the car remains physically
drawing at <=6c, the existing `EV_PROTECT_GRID_FEED` branch may continue Force
Charge after the insurance request drops so Self Use does not drain the house
battery into the car. Treat that as a separate audited reason; do not claim 55%
is a global SoC ceiling.

Immediate rollback: turn the canary enable off. If the inverter does not return
to the normal Brain4 decision, select/verify `Self Use`, then set manual
override `Hold` and investigate.

Standing isolation checks:

```bash
grep -R -n "sensor.brain4_insurance_decision_shadow" \
  /config/automations.yaml /config/packages/*.yaml /config/scripts/*.py \
  | grep -vE 'brain4_insurance_decision_shadow|brain4_shadow|brain4_shadow_scorecard'

grep -R -n -E \
  "select\.fox_work_mode|number\.eva_charge_current|select_option|set_value|service:|action:" \
  /config/packages/brain4_insurance_decision_shadow.yaml \
  /config/scripts/brain4_insurance_decision_shadow.py
```

The first may show only the approved Brain4 reason diagnostic in
`brain4_shadow.yaml`; the second must show no executable action/service/target.
Also verify `select.fox_work_mode` still has exactly one writer in
`brain4_apply.yaml` and `number.eva_charge_current` exactly one writer in
automation `1778531474733`.

**Amber ranked-interval contract — incumbent defect, repaired canary input
2026-07-24.**
`sensor.amber_general_forecast` supplies explicit `start_time`, `end_time` and
mixed 5/30-minute `duration`; `nem_date` is the interval end. The current
`sensor.brain4_ranked_buy_window` treats `nem_date` as the start and always adds
30 minutes. Recorder retained 3,195 rows with `in_buy_window: false`, 63 with no
attribute and **zero true rows** over 30 days.

That incumbent remains unsuitable. The insurance engine/canary now consumes
`sensor.brain4_ranked_shadow` plus its freshness-enforcing buy binary and
preserves exact start/end/duration. Do not regress that path to the incumbent.

- do not use the incumbent ranked entity as a duration/capacity schedule;
- treat solar-sufficiency `insurance_action` as diagnostic only;
- do not feed it into the EV reserve-recovery shadow as a capacity schedule; and
- use the exact ranked engine or raw exact Amber boundaries in any new planner.

**EV reserve-recovery shadow — isolated observer live 2026-07-23.**
The audited 35% entry / 50% target / 21:00-06:00 ranked policy is implemented by
`sensor.ev_reserve_recovery_shadow`; see
`docs/brain_v4/ev-reserve-recovery-shadow-design.md`. Its package contains one
15-minute `command_line` sensor. Its script is Recorder SELECT-only, has no HA
token and emits JSON only. There is no automation, action, helper or consumer.
The Recorder-restored latch intentionally crosses midnight; do not scope it by
calendar date as the midday insurance latch is.

The engine must continue to parse raw exact Amber boundaries. The incumbent
ranked-buy entity remains invalid for capacity/timing and the replacement ranked
shadow remains a separate soaking component; its attributes are comparison
evidence only. The recovery suite has 39 passing checks and its 30-night replay
reached the simulated target on every complete forecast. However, one of the two
retained <=35% arrivals departed before overnight completion and actual price
exceeded the selected forecast ceiling on 10/30 nights. Do not interpret replay
capacity as deadline or price certainty.

Normal observation checks:

```bash
ha_get_state sensor.ev_reserve_recovery_shadow
grep -n "sensor.ev_reserve_recovery_shadow" \
  /config/automations.yaml /config/packages/*.yaml /config/scripts/*.py \
  | grep -v '/config/scripts/ev_reserve_recovery_shadow.py'
grep -n -E \
  "select\.fox_work_mode|number\.eva_charge_current|number\.fox_force_charge_power|select_option|set_value|service:|action:|target:" \
  /config/packages/ev_reserve_recovery_shadow.yaml \
  /config/scripts/ev_reserve_recovery_shadow.py
```

Both greps must return nothing. Healthy live output still remains inert:
`shadow_only=true`, both feed flags false, `actuation_path=none`,
`would_command_amps=0` while source coordination is not ready.

Never connect this recovery result directly to the 0-12 A writer. In
`Self Use` the EV can drain the house battery; in `Force Charge` the inverter
also charges the house battery. A later site coordinator must prove grid source,
respect `brain4_max_grid_draw_kw`, de-rate combined demand and remain behind
Brain4's sole work-mode writer. A trustworthy departure deadline, branch-aware
50% recovery target, circuit/laundry decision and explicit approval are also
required. That is a separate cutover decision.

**Unified shadow scorecard.** Inspect `sensor.brain4_shadow_scorecard` first,
then follow `attention_reasons` / `maturity_blockers` into the owning shadow.
Definitions and future promotion workflow are in
`docs/brain_v4/shadow-scorecard-design.md`. The engine is Recorder SELECT-only;
reload with `command_line.reload`. Its status is evidence, never actuation or
cutover authority. The component set has eight entries from 2026-07-23: load,
price, solar, insurance decision, ranked scheduling, EV recovery, EV modulation
and ledger. Ranked `fail_closed` or an EV-recovery isolation-contract breach is
health degradation; normal ranked-soak, departure-contract, natural-episode and
source-coordination gaps belong in `maturity_blockers` and should leave a
healthy scorecard at `building`.

**Work-mode writer audit.** Do not infer the writer from a state transition.
Reconstruct the `select.fox_work_mode` context and parent context in Recorder,
then inspect `events`/`event_data` for the matching `call_service`. A 2026-07-22
audit found a live legacy cheap-buy automation that bypassed Brain4, plus a
30-second Back-up Modbus readback transient with no service call. The standing
active-config positive-control grep must return exactly one target:

```bash
grep -R -n -E "entity_id: select.fox_work_mode|9ed368eebc979d08fbe348a4e0345b08" \
  /config/automations.yaml /config/packages/*.yaml
# expected: brain4_apply.yaml only
```

**Brain4 grid-cap apply safety.** Before maintaining the apply package, first
select and verify `Self Use`, then set manual override to `Hold`. `Hold` freezes
the current mode; it does not itself return a force mode to safety. Do not use
disarm or shadow mode as a substitute after a force mode has already started,
because both are hard no-write gates.

The live calculation is:

```
base = grid + battery_discharge - battery_charge
headroom = brain4_max_grid_draw_kw - base - brain4_grid_cap_margin_kw
```

Both `brain4_grid_cap_margin_kw` and `brain4_min_charge_kw` default to 1.0 kW.
Invalid inputs or headroom below the minimum refuse Force Charge entry and return
an active Force Charge to `Self Use`; stale operational data returns any active
non-Self-Use mode. Inspect the latest apply trace for `cap_inputs_valid`,
`site_base_load_kw`, `charge_grid_headroom_kw`, `charge_cap_hazard`,
`requested_desired` and `applied_desired`. Apply events/CSV use the corresponding
`*_desired_mode` field names. Do not prove this with an artificial positive
charge: scenario-render the refusal/stale paths, then inspect the next natural
session.

`sensor.brain4_forecast_data_fresh` deliberately requires Solcast-today before
dawn and during daylight, but ignores it after sunset. Amber forecasts remain
required. Confirm `solar_relevance`, `required_entities`, and `ignored_entities`
before diagnosing a stale forecast; unknown sun state fails conservatively.

## Traps that have bitten this system

- **`initial:` on an `input_number` disables state restoration** — the helper
  resets to that value on every restart. Tuning via UI/API alone is **not
  durable**; edit the YAML `initial:` too. Accumulators must carry **no**
  `initial:`. See CURRENT_STATE §3.
- **`"restored": true` on a sensor = registry ghost** that no platform owns.
  Check for a **duplicate `unique_id`** in `core.entity_registry` before
  concluding an integration is broken. Fix via the websocket entity-registry API
  (`config/entity_registry/remove` + `/update`), not by editing `.storage`.
- **Any bare price/SoC threshold will flap.** Give every new threshold
  hysteresis keyed off the live work mode (see CURRENT_STATE §5). This has
  caused two separate flapping incidents, one of them a regression introduced
  immediately after fixing the first.
- **A forecast timestamp may be an interval END, not a start.** Prefer explicit
  `start_time`/`end_time`, honour the supplied duration, clip the current
  interval and test overlaps/gaps. The ranked-buy template treated Amber
  `nem_date` as a start plus 30 minutes; its active flag was never true in 30
  retained days while downstream shadows displayed shifted capacity.
- **Disabled is not the same as absent when auditing writers.** A legacy
  automation can be enabled later, and a UI alias can obscure its actual
  `select.select_option` target. Search entity IDs and device-registry IDs in all
  active YAML, include a positive control, and trace Recorder service calls.
- **Never project an instantaneous/short-window load rate across a long
  horizon.** It amplifies transients into phantom shortfalls. Anchor to measured
  energy averages.
- **Never take a `statistics` mean over a counter that RESETS.** A `utility_meter`
  (or any `total_increasing` sensor) is a sawtooth; its time-average is roughly
  *half* the true per-cycle total and is a physically meaningless number that
  still looks plausible. `house_overnight_energy_avg_7d` did exactly this and
  understated the overnight load term ~2x for months
  (`configuration.yaml:457` over `sensor.house_energy_night`). Average the
  **completed cycle totals** (`last_period`), not the counter's state. See
  CURRENT_STATE §5.1.
- **Check that an average's measurement window matches the horizon you apply it
  to.** The same overnight term was measured over the `night` *tariff* window
  (which excludes the evening peak) but applied to `hours_until_dawn`, which at
  17:45 spans the whole evening peak — and its `min(hrs/10, 1)` scaler was capped
  at 1, so it could never scale *up*. Load varies ~3x across a night
  (~0.56 kW at 03:00 vs ~1.5 kW at 18:00): if the quantity varies over the
  window, the fix is a **profile**, not a bigger constant.
- **⛔ Before removing a term that looks like over-provisioning, check what it is
  masking.** The phantom EV reserve in `overnight_required` (~5.7 kWh) and the
  understated load term (~6 kWh) are near-identical in size and **cancel**.
  Removing the obvious-looking error *first* would have run the battery to the
  inverter floor overnight. Two compensating bugs look exactly like a working
  system — when you find one, look for its partner before you fix it.
- **⛔ `switch.eva_charge` IS NOT TRUSTWORTHY — never control or verify EV charging
  by it.** Proven 2026-07-20: it read `off` while the car was demonstrably drawing
  **12 A**, and flipped to `on` mid-test without being commanded. It is optimistic /
  lagging state that only corrects when a real fleet poll lands. **Control via
  `number.eva_charge_current`; verify via measured `sensor.fox_load_power` delta and
  `sensor.eva_teslamate_charger_actual_current`.** An earlier attempt the same day
  appeared to fail entirely because it was steered and verified by the switch.
- **⛔ The live EV ceiling is 12 A pending the dedicated circuit.** The Tesla
  entity can advertise 16 A (and has advertised higher maxima historically), so
  read the effective target and measured current rather than trusting the
  entity's runtime `max` attribute.
- **Fusion that falls back only on `unknown`/`unavailable` does not survive a STALE
  source.** `binary_sensor.ev_plugged_fused` prefers tesla_fleet and falls back to
  TeslaMate — but a stale-but-**valid** `off` passes straight through. On
  2026-07-20 the car auto-started charging on plug-in at 15:45 while the fleet cable
  signal sat stale at `off` until ~15:58, leaving the guard blind for ~13 min at
  3 kW. **When two sources disagree, prefer the FRESHER one (compare age), not a
  fixed priority.**
- **⛔ VALIDATE MODELS AGAINST PHYSICAL TRUTH, NOT AGAINST DERIVED SENSORS.** The
  overnight load model was built on `sensor.fox_home_load_power` and then
  "validated" by comparing its prediction to that same sensor — it agreed to 0.6%
  while both were wrong by ~2x. On this system the physical truths are **SoC
  drawdown** (`fox_battery_soc` × 40.32) and the **native energy meters**
  (`fox_load_energy_today`, which reconciles with SoC on 6/6 nights). Any power
  sensor built from `fox_invbatpower` inherits its ~276 W phantom-discharge bias
  — see CURRENT_STATE §5.2 for the consumer map. Prefer `sensor.fox_load_power`
  (native, +87 W) over `sensor.fox_home_load_power` (template, +273 W).
- **⛔ Never put multi-line Jinja in a folded (`>`/`>-`) `command:` scalar.** In a
  YAML **folded** scalar, lines indented MORE than the first line keep their
  newlines instead of folding to spaces. A multi-line `{% if %}`/`{% elif %}`
  block therefore injects literal newlines into the rendered command, and the
  `command_line` sensor then produces **nothing at all**: entity registered on the
  platform, no attributes, no log line, never updates. Rendering via
  `/api/template` does **not** reveal it (that endpoint strips whitespace) and the
  command runs fine by hand. Put the logic in template sensors and keep the
  command to a single line of substitutions — it is then observable in the UI and
  testable on its own. Same family as the `shell_command` whitespace trap below.
- **⛔ A fallback default that is a VALID value hides the failure it was meant to
  handle.** `--hours {{ states(...) | float(12) }}` silently supplied a plausible
  12 h window when the source sensor had not initialised yet (a startup race:
  `command_line` fired before its template sensors), and the sensor published a
  confidently wrong number for a full 15-minute `scan_interval`. Make fallbacks
  **impossible** sentinels the consumer rejects (`-1` here), and add an
  `availability:` template so the command does not run until its inputs are real.
  Related to the fail-direction rule below: audit defaults by what they mean, not
  merely by their presence.
- **A `command_line` sensor that reads a FILE cannot tell you its producer died.**
  The last good content keeps parsing, so the sensor keeps serving it and looks
  healthy indefinitely. Give any such sensor an `availability:` template keyed off
  a timestamp *inside* the payload, and put the age in a **separate** sensor with
  no availability template — an unavailable entity exposes no attributes, so
  without that you can see *that* it is stale but not *how* stale. Done for
  `sensor.brain4_ledger` / `sensor.brain4_ledger_age` on 2026-07-19 (20 min = 4
  missed ticks), proven by fault injection.
- **⛔ A `shell_command` that fails still reports success and logs nothing.**
  Calling the service returns `[]` whether or not the script ran. **Verify by
  checking the OUTPUT ARTIFACT's mtime, never by the service call returning
  cleanly.** The tranche-ledger tick died silently for 2 days (2026-07-17 20:15
  → 2026-07-19 21:45) and nothing anywhere indicated a fault — the sensor kept
  serving the last good JSON, so it looked healthy.
- **Never use Jinja's whitespace-stripping comment delimiters inside a folded
  (`>`) `shell_command`.** YAML folds the lines with spaces, then Jinja strips
  them, **gluing the previous argument to the next**:
  `--mode "Force Charge"--seed-basis 0.1178` → `shlex` yields
  `--mode` = `Force Charge--seed-basis`, the number becomes a stray positional,
  argparse exits 2. Use plain `{# … #}`. **Verify by rendering the template via
  `/api/template` and `shlex.split`-ing the result** — reading the YAML will not
  show you this. (Related gotcha: the closing stripped-comment token cannot be
  written literally *inside* a Jinja comment either — it terminates it early.)
- **Validate a model's output against measured history before trusting it.** The
  overnight defect was invisible from the code and from the sensor value (5.5 kWh
  reads perfectly plausible); it only appeared when the projection was compared
  against actual recorder load data for the same window. A sensor that reads
  plausibly is not a sensor that reads correctly.
- **A probability needs calibration, not just a plausible percentage.** Count
  distinct forecast days, not thousands of correlated five-minute rows. Keep
  historical and forecast-calibrated views visible, cap the young forecast's
  influence, and score observed coverage/Brier error before any consumer exists.
- **Do not weight the same evidence twice.** Local weather is useful for household
  load. Amber's price forecast already incorporates market demand, renewables and
  weather expectations, so separately weighting local weather in the price
  likelihood would create false confidence. Season remains an independent
  historical weight.
- **Recorder does not retain every large integration attribute.** Solcast's full
  `detailedForecast` exists in the API/cache but was absent from recorded state
  attributes. Confirm historical availability before designing a replay. The
  solar archive reads `/config/solcast_solar/solcast.json` and normalises slot
  dates to Brisbane time; raw UTC dates split a local solar day at 10:00 AEST.
- **Young forecast archives must be neutral, not pessimistic by accident.** Do
  not infer a revision from one snapshot or compare different remaining
  horizons. The solar shadow requires two distinct snapshots and an older
  comparable baseline before applying revision weight.
- **Whole-site load includes EV charging.** Until a physically trustworthy
  EV-excluded history exists, label it explicitly and never add its P90 to a
  separate EV reserve. The stale Fleet charger-power history is not a safe
  subtraction source; recent TeslaMate history is not yet long enough.
- **Don't gate live decisions on forecast sensors.** `arb_solar_pressure_kwh` is
  a 24h forecast and reads high at night; use live surplus for source gating.
- **Prefer integration entities over raw modbus registers.** A curtailment
  attempt failed for months writing a guessed register (51803);
  `number.fox_export_power_limit` works and read-back confirms it.
- **Audit fallback defaults by FAIL DIRECTION, not presence.** `| float(0)` on a
  sensor whose `0` means something permissive is a fail-open waiting to happen.
  `cost_basis_per_kwh` returned `0` when it had no data — downstream that means
  "this energy was free" — and the sell bar collapsed 15.1c → 6c for 2h47m
  during the 17 Jul outage, with the validity flag still green. Worse, it and
  `anchor_valid` failed open from the *same* root cause (SoC unavailable → 0.0):
  correlated failure wearing a defence-in-depth costume. Prices now default 999
  (buy) / −999 (sell); unknown cost basis returns a 999 sentinel.
- **A counterfactual cannot reuse a gate that embeds the incumbent decision.**
  `sensor.brain4_replacement_risk_acceptable` includes both the replacement test
  **and the live blended cost bar**. Reusing its recorded True/False state in a
  cheapest-tranche replay makes every incremental tranche opportunity fail by
  construction. Recompute `export >= replacement/rte + friction + margin`
  independently, then apply sell-enable, SoC-floor, and ranked/hard-window gates.
  This bug was caught while reviewing the 20 Jul ledger replay harness.
- **Never positively match a string you have never observed.** `ev_drawing_power`
  was built on `charging_state == 'Charging'`, but that exact token had never
  appeared on this broker (only `Stopped`) because the car had not charged since
  TeslaMate was exposed. A wrong token = a sensor that silently never fires and
  looks healthy, undetectable until the condition finally occurs. Prefer numeric
  signals: `charger_power > 0.5` cannot be wrong about vocabulary.
- **Retained MQTT lies convincingly.** If the publisher dies, its last values
  persist forever and still look fresh — HA's `last_changed` only moves when a
  value *changes*. Gate every retained-MQTT dependency on a liveness signal
  (`binary_sensor.teslamate_running`).
- **After a scripted multi-site edit, re-grep the target.** `str.replace` hits
  every match: one edit stripped variable definitions out of the write gate while
  the expression still used them, which would have left undefined vars in the
  gate, evaluated falsy, and silently stopped Brain4 controlling the battery.
- **`initial:` bites on RESTART, not on reload.** Verified 17 Jul by snapshotting
  all 50 brain helpers across an `input_number.reload`: zero changes.
- **Deleting YAML entities strands dashboard cards and leaves registry ghosts.**
  Check `lovelace.dashboard_brain4_shadow` (the only live dashboard) and clear
  ghosts via the websocket registry API.
- **`brain4_shadow.yaml` holds TWO near-identical copies of the decision logic** —
  the `Brain4 Decision` template and the `Brain4 Reason` mirror. Any change to one
  must be made to the other, and `str.replace` will silently hit both. After every
  edit, check they agree:
  ```bash
  grep -c "set ev_protect ="  # must be 2, and both must carry the same terms
  ```
  A consistency sweep on 2026-07-17 found `profitable_sell` had drifted: the
  decision defaulted `required_profitable_sell_price` to `float(999)` (fails
  closed) while the reason used `float(0)` (fails open) — so if that sensor ever
  went unavailable the decision would correctly refuse to sell while the reason
  string claimed `RANKED_SELL`. A diagnostic that lies exactly when you are
  debugging is worse than no diagnostic.
- **Test the economics of EVERY effect of a control action, not just the intended
  one.** `ev_protect` emitted Force Charge to stop the car draining the battery,
  and was correct about that — but Force Charge *also* fills the battery from
  grid. On its first live charge it spent $1.64/hr filling a battery that was
  already COVERED, to save $0.06/hr. Correct intent, untested side effect.

## Rollback
Every change should have a `.bak_pre_*` alongside it and a git commit. To roll
back: restore the `.bak`, `check_config`, reload the domain, verify.


## Workspace coordination policy

Read-only inspection is pre-authorized. Before any tracked write, read /config/AGENTS.md and /config/docs/WORKSPACE_COORDINATION.md. The NUC checkout is authoritative: synchronize edits to it, validate, write one remote session log, sync that log to the NUC, commit and push origin/main, then pull the committed state to every connected working mirror before it resumes work.
