# Brain4 Step 3 — Overnight Load Model Cutover

**Status:** LIVE from 2026-07-24 (`config/packages/brain4_shadow.yaml`,
`sensor.brain4_overnight_required_kwh`). Step 3 of the six-step cutover plan
(plan file `logical-giggling-music.md`; Steps 1 grid-cap safety and 2 EV
decontamination shipped 2026-07-23; Step 4 ranked-engine shadow soaking from
2026-07-24; Steps 5/6 not started).

## What changed

`sensor.brain4_overnight_required_kwh`'s load term now reads
`sensor.brain4_shadow_overnight_load` (the Step 2 EV-decontaminated
median-hour-of-day profile) instead of `house_overnight_energy_avg_7d_clamped`
(a `statistics` sensor that time-averages a daily-resetting `utility_meter` and
reads roughly half the true nightly total — see CURRENT_STATE.md §5.1 for the
full historical defect analysis).

The cutover is gated and fails safe: it requires `state_attr(
'sensor.brain4_shadow_overnight_load', 'ev_subtracted') == true` (the Step 2
matched-days/coverage gate) and a non-`unknown`/`unavailable` shadow value. On
either failure it falls back to the **exact pre-cutover formula**
(`house_overnight_energy_avg_7d_clamped × min(1, hours_until_dawn/10)`) —
fail direction is toward the long-proven old number, never toward an untrusted
one. A new `load_source` attribute on the sensor (`shadow_decontaminated` /
`fallback_sawtooth_mean`) makes the active path observable without re-deriving
it from the raw numbers.

The EV term, safety buffer and `horizon_frac` scaling are unchanged — Step 2's
own design principle holds: the shadow differs from live in exactly one term
(the load), so cutting over does not introduce a new EV double-count.

## Why now (24 Jul)

The two gate conditions the plan required before Step 3 could open were
checked retroactively against recorder history the same day:

1. **Tonight's (23→24 Jul) gated projection vs physical dawn truth.** Physical
   truth (ΔSoC×40.32 + grid import − EV, sunset 17:12 → sunrise+1h 07:36):
   56%→28% SoC (11.29 kWh) + 4.20 kWh import − 5.80 kWh EV (integrated
   `eva_teslamate_charger_power`, used in preference to the `charge_energy_added`
   counter, which drifted non-monotonically that night) = **9.69 kWh actual**.
   The sunset-anchored shadow prediction that evening was **9.36 kWh** (delta
   0.33 kWh); the plan's own cited snapshot of 8.39 kWh (taken ~53 min into the
   evening, not at sunset) gives delta 1.30 kWh. Both clear the ≤1.5 kWh gate.
2. **As-of 24 Jul replay gate.** `brain4_load_profile.py --as-of "2026-07-24
   07:36:00"` and the live shadow sensor both show `ev_subtracted: true`,
   `ratio_ok: true` (0.821–0.828), `matched_days_min: 6` (≥5 required). Pass.

Both conditions cleared, so the scoring check that was supposed to run at
07:45 that morning (it never did — no HA automation, cron job, Claude Code
cron, cloud routine, or Codex schedule was ever actually wired up for it, only
described in the plan file) was performed retroactively and reported
UNBLOCKED before this cutover was prepared.

This also directly targets a live regression found the same day: work-mode
changes/day had crept back up to 14–18 (vs the 17–20 Jul post-fix low of
2–9), and the 22 Jul spike traced to `binary_sensor.ev_plugged_fused` turning
on and the bridge's `overnight` gap hovering `-0.01` to `-0.08` kWh around
zero for ~6 hours while plugged in — a threshold-hover artifact of the old
sawtooth-mean term, not a new bug. The corrected median-hour-of-day profile has
no daily reset and should not reproduce this specific hover pattern; this is
an expectation to watch, not yet proven over multiple nights.

## Deployment record (2026-07-24)

- Session Sync Checklist run first (A–E all pass).
- Consumer search: `sensor.brain4_overnight_gap_kwh` (same file, unchanged
  formula, reads the new value by entity state) → Brain4 Decision/Reason twin
  templates (`max(bridge_gap, overnight_gap)`, `driver` label) — both consume
  by entity state, no duplicate formula to keep in sync. Also
  `sensor.brain4_shadow_overnight_required_kwh` (`brain4_load_shadow.yaml`),
  which derives its own EV term from `overnight_energy_kwh` — that attribute
  is kept meaningful post-cutover (now reports whichever load term is
  active), so the derivation still holds; the shadow sensor is now
  numerically redundant with live (kept as a live cross-check, not deleted).
  `brain4_solar_sufficiency_shadow.py` only reads `safety_buffer_kwh` from
  this sensor's attributes — unaffected.
- Dry-rendered the exact new Jinja via the read-only `/api/template` endpoint
  against live data before touching any file: correctly computed
  `load_source=shadow_decontaminated`, matched the live shadow value.
- Backed up `brain4_shadow.yaml` (`*.bak_pre_step3_cutover_20260724_191540`).
- Deployed under `input_select.brain4_manual_override = Hold` (write gate
  closed, `fox_work_mode` frozen at the pre-existing `Self Use`).
- `check_config` → valid. `template.reload`.
- Verified: new sensor state 9.81 kWh (`load_source: shadow_decontaminated`,
  `overnight_energy_kwh: 6.87`) vs prior ~7.9–7.95 kWh; `overnight_gap_kwh`
  −22.47, `bridge_gap_kwh` −30.05 (both still deeply SURPLUS — no mode-flip
  risk at 91% SoC); decision/reason unchanged (`Self Use`, bridge `SURPLUS`);
  zero brain4/template errors in the preceding 5 minutes;
  `brain4_documentation_audit.py` still PASS (61 helpers, 217 entity refs,
  unchanged — no new entity was introduced, only a new dependency edge and one
  new attribute on an existing sensor).
- Restored `input_select.brain4_manual_override = Auto` (~90 s in Hold total).

## What to watch

- `attributes.load_source` on `sensor.brain4_overnight_required_kwh` — if it
  ever reads `fallback_sawtooth_mean` outside of a genuine EV-telemetry gap,
  investigate; that means the Step 2 gate flipped.
- Work-mode changes/day over the next several nights, specifically whether the
  22 Jul-style near-zero `overnight` gap hover recurs on a night the EV is
  plugged in. Compare against the 22 Jul reference case.
- `sensor.brain4_shadow_overnight_required_kwh` should track `sensor.
  brain4_overnight_required_kwh` almost exactly from now on; a persistent
  divergence would indicate the EV-term derivation (§ consumer search above)
  has drifted.
- No live sell has ever executed in this system's history; this cutover does
  not touch the sell side and is not expected to change that.

## Rollback

Restore `config/packages/brain4_shadow.yaml` from
`brain4_shadow.yaml.bak_pre_step3_cutover_20260724_191540`, `sudo tee` back to
`/config/packages/`, `check_config`, `template.reload`. No helper values, EV
control law, grid cap or any other package were touched by this change, so
rollback is isolated to this one file.
