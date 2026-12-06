# Session log — insurance + EV cheap-window canary

**Started:** 2026-07-24 09:45 AEST  
**Scope:** carefully accelerate the solar-sufficiency/insurance path for natural
1-3c/kWh ranked windows while giving the plugged EV a useful charge inside the
existing site cap.

## Baseline

- Branch `main`, initial worktree clean, HEAD `60701ae`.
- Live source was synced down first. `rsync` returned the known exit 23 only for
  protected runtime files; the scoped package/script/doc hashes matched and the
  git worktree remained clean.
- Brain4: armed, shadow off, manual `Auto`, operational data fresh, sole work-mode
  writer in `brain4_apply.yaml`.
- 09:34 AEST: inverter `Self Use`; house battery 15.3% / 6.133 kWh; load
  4.806 kW; PV 3.137 kW; battery discharge 1.673 kW; grid import 0.002 kW;
  import 10c/kWh.
- Solar sufficiency: 89.3% shortfall risk, medium confidence, 15.0 kWh insurance
  recommendation, 48.9% target.
- Exact ranked engine healthy. Its six 180-minute buy slots were 11:00 and 11:30
  at 3c, 13:30 at 2c, 14:00 at 1c, and 14:30/15:00 at 2c.
- Incumbent insurance decision was `invalid_hold` solely because it still read
  the stale/broken legacy ranked window.
- EV: home and fused-plugged, 65% toward 80%, expected top-up 10.5 kWh, laundry
  `Idle`. `number.eva_charge_current` held a latent 12 A setpoint but actual
  current was 0 A. TeslaMate was stopped, so the live writer correctly could not
  act until liveness was restored.
- Known live safety defect confirmed in documentation/code: the promoted EV law
  did not consume the shared laundry-circuit state.

## Approved design

No second writer was added.

1. The SELECT-only insurance engine now consumes
   `sensor.brain4_ranked_shadow`, requires `status: ok` and age <=3 minutes, and
   preserves exact start/end/duration.
2. A new fail-closed
   `binary_sensor.brain4_insurance_canary_charge_request` requires:
   explicit enable; healthy same-day latch; medium/high confidence; >=0.1 kWh
   proposed; exact ranked-buy freshness binary on; current price <=3c/kWh;
   09:00-16:00/daylight containment; and fast SoC below the lower of the model
   target or 55%, with 0.5% release margin.
3. The twin Brain4 decision/reason templates consume only that request.
   `brain4_apply.yaml` remains the only inverter writer and retains armed,
   freshness, manual, cooldown and battery-aware 10 kW site-cap enforcement.
4. During an approved Force Charge, EV priority is 12 A at laundry `Idle`, 6 A
   at `Active`, and 0 A at `Heavy`/invalid. EV/house demand is therefore part of
   site base load and the inverter receives only remaining safe headroom.
5. Immediate rollback is canary enable off. If normal control does not resume:
   verified `Self Use` then manual `Hold`.

The 55% value caps the insurance request, not all existing Brain4 reasons. If
the car remains physically drawing at <=6c after the insurance target is met,
the existing `EV_PROTECT_GRID_FEED` branch may independently retain Force Charge
to avoid draining the house battery into the EV. House SoC can therefore rise
above the insurance target while the car still needs energy; the site cap and
12/6/0 A laundry limits remain authoritative.

## Files changed

- `config/scripts/brain4_insurance_decision_shadow.py`
- `config/packages/brain4_insurance_decision_shadow.yaml`
- `config/packages/brain4_shadow.yaml`
- `config/packages/ev_modulation_shadow.yaml`
- `docs/brain_v4/Ground-Up-Model/tests/test_brain4_insurance_decision_shadow.py`
- canonical and live-mirror Brain4/EV design, state, runbook, helper, scorecard
  and handoff documentation.

## Local verification

- Insurance policy unit tests: 11/11 passed, including exact five-minute
  interval capacity/end-time preservation.
- Combined insurance, solar-sufficiency and scorecard suite: 28/28 passed.
- Ranked-engine oracle: all 44 checks passed.
- YAML parse: changed package files passed.
- Twin-template invariants: `set ev_protect =` count 2;
  `set insurance_canary =` count 2.
- Writer audit: `select.fox_work_mode` target remains only in
  `brain4_apply.yaml`; `number.eva_charge_current` target remains only in
  automation `1778531474733`.

## Maintenance/deployment record

- Reconfirmed inverter `Self Use`, then set manual override to `Hold`.
- Full Supervisor backup request exceeded the connector's five-minute response
  window. It subsequently completed successfully as protected backup
  `d4d78307`, 15,157,227,520 bytes, Home Assistant included, database excluded.
  Its normal add-on quiesce briefly stopped PostgreSQL; the first TeslaMate
  start therefore exited on `admin_shutdown`. PostgreSQL returned healthy and
  TeslaMate was restarted successfully.
- Scoped pre-change copies were also made at
  `/config/backups_pinned_audit/pre_insurance_ev_canary_20260724_0945/`.
  Their SHA-256 hashes match the four recorded pre-change files.
- Staged/deployed exactly four control files and nine documentation/session-log
  files. Local/live SHA-256 hashes matched for every file.
- Home Assistant full configuration check: `valid`, no errors.
- Narrow reload sequence succeeded: input booleans, input numbers,
  command-line, templates. No automation reload or restart.
- Post-reload decision: healthy exact ranked input, latch `held`,
  `waiting_ranked_buy`, 14.978 kWh proposed/planned, target 48.4%, four exact
  afternoon plan segments, `error: null`.
- Canary enabled while manual `Hold` remained active. At 10c/outside the exact
  ranked window, request stayed off with
  `block_reason: outside_exact_ranked_buy`; Brain4 decision remained `Self Use`.
- TeslaMate recovered to on. Its recovery triggered the sole EV writer. The EV
  was already naturally charging from measured solar: target/effective 12 A,
  TeslaMate actual 9 A / 2 kW, laundry `Idle`, grid ~0.02 kW, house battery
  charging ~0.98 kW, voltage 232.1 V.
- Returned manual override to `Auto`. Effective desired/current inverter mode
  remained `Self Use`; write gate reopened.
- No Brain4/template errors appeared in the live system log.
- A second live writer audit found the sole `select.fox_work_mode` action at
  `/config/packages/brain4_apply.yaml:459` and the sole EV-current action at
  `/config/automations.yaml:3471` (line 3426 is that automation's state
  trigger).
- SHA-256 parity was rechecked after deployment for all four control files,
  eight mirrored documentation files and this session log; every local/live
  pair matched.

## Live verification

Negative-gate and solar-EV checks passed. At 10:04 AEST the canary remained
enabled but correctly off (`outside_exact_ranked_buy`) at 10c/kWh; the ranked
engine was fresh/`ok`, Brain4 and the inverter remained `Self Use`, house SoC
was 16.1%, the EV had risen to 66% toward its 80% target, and the EV remained
authorised at 12 A with TeslaMate reporting 9 A / 2 kW. Natural positive
exact-ranked Force-Charge/12 A/site-cap verification at the future 11:00 3c
interval remains pending and is not claimed by this deployment record.
