# Session Log — EV Reserve-Recovery Design and Readiness Audit

- Timestamp: 2026-07-23 15:57:31 AEST
- Scope: documentation and read-only live/Recorder audit only
- Functional changes: none
- New HA entity/helper/package/script/automation: none
- Reload: none; no HA domain changed

## Request

Write up the proposed lower EV reserve/recovery policy before deployment, audit
everything already planned or shadowed, and identify gremlins that could break
the plan.

## Baseline

- Live HA host was treated as source of truth.
- Canonical docs, repo mirror and live docs matched byte-for-byte before edits.
- Active configuration hashes for `brain4_economics.yaml`,
  `brain4_statistical_shadows.yaml`, `ev_modulation_shadow.yaml`,
  `ev_charge_guard.yaml` and `automations.yaml` matched the live host.
- Relevant live config-entry EV helper definitions were inspected read-only;
  `.storage` was not edited.
- Existing unrelated worktree changes/backups were preserved.

## Read-only evidence

### EV policy and demand

- Live reserve override: 55%; ordinary target: 80%.
- At 43-44% SoC the fixed expected top-up and
  `arb_ev_expected_kwh_today` were both 25.9 kWh.
- 30-day Recorder sample: 29 genuine plug arrivals; 2 at/below 35% (32% and
  35%); 7 at/below 55%; minimum SoC 32%.
- Recorded range was about 131 km at 32% and 142 km at 35%, versus the 75 km
  routine buffer.
- A 35% -> 50% change is 10.5 kWh stored/about 11.7 kWh grid at 90%
  efficiency.

### Price model

- Retained overnight <=6c occurrence: zero.
- Illustrative cheapest 4h15 within 21:00-06:00 averaged 17.08c/kWh.
- 18c covered 21/30 nights, 20c 29/30, 21c 30/30 for that duration.
- Live price shadow: confidence `building`, 6 calibration days, 88.8% chance
  of at least one <=10c interval in 24 hours.
- Scorecard: only 2 completed price and 2 completed load outcomes.
- Conclusion: reuse the calibration/history pattern, not the headline
  probability as a recovery authorisation.

### Ranked interval defect

- Live Amber attributes contained explicit mixed 5/30-minute
  `start_time`/`end_time`/`duration` rows.
- `nem_date` matched the interval end.
- `sensor.brain4_ranked_buy_window` treated `nem_date` as a start and added
  30 minutes while dropping the real duration.
- Recorder count over 30 days: 3,195 `in_buy_window: false`, 63 missing,
  **zero true**.
- Impact:
  - live Brain4 ranked-buy branches have no demonstrated active interval;
  - solar `insurance_action` ranked gating is untrusted;
  - insurance-decision slot timing/planned capacity is untrusted; and
  - the future EV recovery shadow must consume normalised exact intervals, not
    the ranked entity.
- Existing affected shadows remain isolated, so this finding caused no new
  actuation.

### Laundry and source coordination

- At about 15:40 AEST:
  - laundry status `Heavy`;
  - laundry load about 1,839 W / 8.28 A;
  - legacy guard `Pause - laundry heavy`;
  - promoted EV law `OVERRIDE_below_reserve = 12 A`; and
  - TeslaMate actual current 12 A.
- The promoted law no longer contains the laundry de-rate described in its
  design. Preserve that gate until the ordered dedicated circuit is explicitly
  commissioned.
- EV amperage does not prove source:
  - `Self Use` may drain the house battery;
  - `Force Charge` also fills the house battery and shares the site grid cap.
- A later site/inverter coordinator is required. Never feed the future shadow
  directly into the current 0-12 A writer.

### Other blockers

- Four target/top-up/reason/current template helpers remain config-entry backed;
  no `.storage` edit is permitted.
- Changing reserve to 35% alone still charges toward 80%; changing the ordinary
  target to 50% would suppress normal solar/very-cheap opportunity charging.
- Everyday departure has no trustworthy deadline:
  `ev_calendar_trip_start` was stale from 2026-05-20 while the trip boolean was
  off. The proposed shadow uses a versioned 06:00 default and reports its source.
- Runtime Tesla current maximum still advertises 15/16 A and can renegotiate on
  unplug; the future policy retains a double 12 A software clamp plus physical
  verification.

## Documented design

New canonical design:

- `docs/brain_v4/ev-reserve-recovery-shadow-design.md`

Policy:

- two-scan latch at/below 35%;
- recovery target 50%;
- exact cheapest sufficient intervals inside 21:00-06:00;
- proposed emergency entry at/below 20%, initial target 25%;
- latch persists across restart and midnight by recovery episode/policy
  revision;
- normal solar/<=6c opportunity remains a separate path toward 80%;
- trip target remains separate; and
- isolated future implementation has no HA token, service or actuator path.

Updated references:

- `docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- `docs/brain_v4/ev-amperage-modulation-design.md`
- `docs/brain_v4/statistical-shadow-design.md`
- `docs/brain_v4/solar-sufficiency-shadow-design.md`
- `docs/brain_v4/insurance-decision-shadow-design.md`

The EV modulation document's contradictory "keep 55%" paragraph was replaced
with the branch-specific policy boundary and the current laundry gap.

## Backups

Created on the live host before publishing:

- `/config/docs/START_HERE.md.bak_pre_ev_recovery_design_20260723_154525`
- `/config/docs/brain_v4/CURRENT_STATE.md.bak_pre_ev_recovery_design_20260723_154525`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md.bak_pre_ev_recovery_design_20260723_154525`
- `/config/docs/brain_v4/ev-amperage-modulation-design.md.bak_pre_ev_recovery_design_20260723_154525`
- `/config/docs/brain_v4/statistical-shadow-design.md.bak_pre_ev_recovery_design_20260723_154525`
- `/config/docs/brain_v4/insurance-decision-shadow-design.md.bak_pre_ev_recovery_design_20260723_154525`
- `/config/docs/brain_v4/solar-sufficiency-shadow-design.md.bak_pre_ev_recovery_design_20260723_154525`

## Validation

- `git diff --check`: clean for the documentation change.
- Canonical/live SHA-256: exact match for all eight published docs.
- HA config check: `valid`, no errors or warnings.
- No reload performed because only documentation changed.
- Active-file standing isolation greps: no unexpected output.
- `sensor.ev_reserve_recovery_shadow`: entity not found, as intended.
- `scripts/sync-ha-down.sh` completed the scoped transfer and returned the known
  rsync exit 23 for five unrelated protected files
  (`backups_pinned_audit`, three ESPHome device-builder files and
  `zigbee2mqtt/secret.yaml`). Canonical/mirror hashes for all scoped docs match.
- Post-publish live control remained incumbent:
  - Brain4 decision/work mode `Self Use`;
  - EV branch `OVERRIDE_below_reserve`;
  - target/setpoint/actual 12 A; and
  - proposed recovery entity absent.

## Outcome and safest next step

Documentation is complete; functional deployment remains blocked.

The safest next implementation is a pure replay/test harness for mixed-duration
Amber interval normalisation and the 35% -> 50% state machine. Only after those
tests and retained-history replay pass should an isolated command-line shadow
be proposed. The ranked-window repair is a separate live Brain4 change and must
not be bundled into the inert EV shadow.
