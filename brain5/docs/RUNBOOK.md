# Brain v5 independent shadow operations

Source: `apps/brain5_shadow/`. Version: 0.1.0.
Design and frozen raw-input contract: [DESIGN.md](DESIGN.md).
Delivery: [Story 459](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/459).

## Installation contract

Install as a local Home Assistant managed app from `/addons/brain5_shadow`;
Supervisor slug `local_brain5_shadow`. The source directory must be absent on
first installation. Verify source hashes against the tested candidate before
Supervisor builds it. No files are copied over the incumbent `/config` control
tree, and no Core reload/restart is needed.

The app uses the official Python 3.13 slim container base and the standard
library only. Its manifest exposes no host port, config share, device, Docker
socket or Supervisor-management capability. It needs Core API proxy permission;
the application only implements whitelisted GET requests. No permanent token is
entered into options; Supervisor injects and manages its app token.

Read relevant live control hashes and compare them again after installation.
Pre-existing apply-file drift between the repository and live is not repaired by
this release. The release candidate is an explicitly authorised isolated
experiment; its engineering PR remains separate from any production cutover.
Never merge unrelated pending workspace changes just to publish this app.

Reload the local app store, install `local_brain5_shadow`, start it, and inspect
its Supervisor state/logs plus `/api/status` on its ingress server. Supervisor
may build for several minutes; do not restart Core. Verify a full fresh cycle
and restart only the new app to prove restart recovery. The native Test Cases
in [TEST_PLAN.md](TEST_PLAN.md) record the observations.

## Operator view

Open **Settings → Apps → Brain v5 Independent Shadow → Open Web UI**.
Ingress supplies Home Assistant authentication. There is no separate password
and no externally exposed port. The page shows central/stress plans, source and
profile quality, forecast conditional benefit, advisory next action and blockers.

`observing` means a valid current model with a mature load profile. `warming`
uses a labelled bootstrap load estimate. `invalid` identifies unusable inputs.
`disabled` is the explicit option stop; `expired` prevents an old status from
appearing fresh if the worker stalls. None of these states grants actuation.

The positive/negative battery power in the table is proposed AC charging/
discharging. The advisory mode says `Force Charge` only when the plan imports
from the grid while charging; solar-only charging is `Self Use`. Dollars are
forecast conditional comparisons, not measured bills.
The stress scenario is not a calibrated probability or a worst-case guarantee.
Model/hardware/EV coupling assumptions remain visible promotion blockers.

## Settings, data and isolation

- App options: `enabled` and `interval_seconds` (30–300, default 60).
  Set enabled false and restart only this app to apply an option immediately.
  Stop the app for a complete collector stop. Both operations leave live
  controllers and physical settings alone.
- Planning policy: owned `policy.json`, including 10% reserve, equipment-bounded
  100% ceiling, conservative power limits and the frozen EV policy snapshot.
  Policy changes require tracked source review/rebuild and a new digest.
- Private persistent `/data`: atomic `latest.json`, `profile.json`, Supervisor
  `options.json` and daily `inputs-YYYY-MM-DD.jsonl` archives. Snapshot entries
  include as-observed raw input curves, the generated plans, source/policy
  digest and profile used. They exclude tokens and location coordinates.
- Input archives retain 14 days, capped at 80 MB/day (`archive_max_mb_per_day`).
  A valid snapshot is about 110 kB, so a full day of valid five-minute
  snapshots is about 32 MB; the earlier 30 MB cap would have dropped evening
  evidence. Each five-minute bucket holds its first cycle and, if that was
  invalid, its first valid plan. Runtime data is not Git source. Preserve
  wanted evidence before uninstalling the app.
- A short `current_price_interval_invalid` after each five-minute boundary is
  normal: Amber has not yet published the new interval's price. The worker
  retries every 15 seconds until it has.
- The Supervisor watchdog checks worker heartbeat independently of model-input
  health. Invalid Amber/Solcast data does not cause repeated app restarts.
- Neither the app source nor its data references predecessor controller files,
  helpers or databases. Stop/remove this app without touching those surfaces.

## Rollback and removal

For a candidate failure, stop only `local_brain5_shadow`. If wanted, uninstall
that app through Supervisor after preserving its evidence. This discards only
its own private app data under the normal app-uninstall flow. Remove its local
source directory only after confirming the app is stopped/uninstalled and the
directory still matches this release. Retain Git and the historical session log.

No physical state was handed over, so rollback requires no inverter/EV command,
helper restoration, Core restart or old-controller redeployment. Do not remove
or disable Brain4, the current EV guard or shared raw integrations as rollback.

Future cleanup is governed by DESIGN.md's cutover sequence: prospective soak,
commissioned limits and calibrated model, compatible independent EV interfaces,
one physical writer, controlled handover, zero-consumer audit and scoped removal.

## Installed release — 13 November 2026

Version 0.1.0 is installed, protected, started, boot-auto and watchdog-enabled.
The app's own restart and final rebuild retained its profile and produced fresh
`observing` results. At 22:51 AEST it had 54 plan intervals over 23.65 hours,
at least six valid days per load-profile bucket, no missing metering sources
and an app-owned prospective archive. These are installation observations, not
the prospective 14-day soak or proof of realised savings.

- Deployed runtime source digest:
  `112acad9042eb0327b6144bf9c44dc6de7fd954edfd64527bd5d4e969f91b4a6`.
- Policy digest:
  `1c2ef42f15cdf8dc3a59cd53a5c806617a80be20ab64bb262862a9a0278850c4`.
- Official Python base pinned to digest
  `e48f59cdba69a3cbd9ed2cf0f348d90d45a8d350d98134cf1070bc106ee9ed90`.
- Repository validation: 17 tests passed, including model oracles, failure
  injection, HTTP write rejection and independence checks.
- The four checked incumbent control-file hashes stayed unchanged. The live
  apply file was deliberately not replaced by the differing repository copy.

### Update 0.1.1 — 14 November 2026 (Task 472)

The first night of 0.1.0 showed that only 65% of cycles were valid (173 of 516
failed `price_stale`) and 90 of 108 archived snapshots were invalid. Version
0.1.1 raises the current-price age limit from 180 s to 420 s, keeps the first
valid plan of each five-minute bucket, retries after 15 seconds while Amber has
not yet published the new interval, raises the archive cap to 80 MB/day and
reports solar-only charging as `Self Use` instead of `Force Charge`.

Evidence recorded before this update (archive entries with `version` 0.1.0) is
mostly invalid snapshots. Start the 14-day soak count from 14 November 2026
08:00 AEST, and filter on `version` when analysing the archive.

- Updated through Supervisor at 07:52 AEST; only this app restarted. Profile
  and archive were preserved.
- In the first 16 minutes 17 of 18 cycles were valid; the one invalid cycle
  was the expected post-boundary `current_price_interval_invalid`. All four
  five-minute buckets hold a valid plan.
- With 2.66 kW PV, 0.36 kW demand and no grid import the advice read `Self Use`.
- Runtime source digest:
  `597639b084c96760387d2f16a14cd088c4e35121c225d2fff0aaef2dd78874ac`.
- Policy digest:
  `3bdc93c37a38d42657963324c03fab2716e3c9c6d6649081479b5e353ac94f1d`.
- Repository validation: 20 tests passed. The four incumbent control-file
  hashes were unchanged before and after.

Rollback: restore the five app files from commit f488159 to
`/addons/brain5_shadow`, reload the store and rebuild only this app.

### Update 0.1.2 — 23 November 2026 (below-reserve recovery)

On 23 November SoC drained to 9% at 05:41 AEST and returned to 11% at 07:14.
Every cycle in that window (and any cycle at exactly 10%, because the 1% SoC
uncertainty margin is subtracted first) was `invalid` with
`battery_outside_policy_envelope`: 185 of 2,345 logged cycles from 21 to 23
November. A controller that stops planning when the battery is low cannot be
promoted. 0.1.2 plans a recovery instead (DESIGN.md, "Below-reserve start"):
no discharge below the floor, never back under it once regained, and the
result reports `start_below_reserve` and `reserve_recovered_ts`.

The change alters which cycles are valid during the soak. Filter the archive on
`version` and score 0.1.2 cycles separately from 0.1.1.

- Repository validation: 24 tests pass (4 new: below-reserve recovery with 30
  randomised starts, brute-force oracle from an empty battery, unchanged state
  grid at/above reserve, and live-shaped `inventory()` at 10%, 9% and 0.5%).
  The 4 new tests fail against 0.1.1.
- Live read-only dry run (23 Nov, bootstrap profile, SoC overridden): 9% and
  10% produce valid plans with no below-floor discharge, recovering to the
  floor by about 08:05–08:15 from morning PV.

Rollback: restore `planner.py`, `sources.py`, `app.py` and `config.json` from
the 0.1.1 commit (5b4c3be on `work-item/459-brain5-shadow-review`) to
`/addons/brain5_shadow`, reload the store and rebuild only this app.

### Update 0.1.6 — 7 December 2026 (advice rule: real grid charging only)

0.1.5 did not stop the flapping (about 20 flips 14:18–16:12 live). A read-only
recording of Brain5's raw inputs every 30 s from 16:18 to 17:03 (81 valid
cycles), replayed offline, showed the real cause. Most "Force Charge" advice
was a 0.2–0.7 kW PV trickle into the battery plus a few Wh of house import.
The rule (battery charging AND any import, 1 Wh thresholds) called that Force
Charge. 0.1.5 summed a 120 s window, which also paired PV charging in one slot
with import in another slot, so it flipped more than 0.1.4 (15 vs 0 flips over
the recording).

0.1.6 moves the rule to `planner.advise()`:
- Window `advice_window_s` 600 s from now.
- Only battery energy that came from the grid in the same slot counts
  (min(battery charge, import)), and the mirror for discharge to the grid.
- Force Charge/Discharge needs `advice_min_kw` (1.0 kW) averaged over the window.
- Price guard: do not act now for a move the plan makes later in the window
  unless the current price is within `advice_price_tolerance` (2c) of the price
  where the plan acts. 2c, not 0.5c: Amber's next-slot forecasts often sit just
  under the live price, which would defer real cheap charging.

Replay of the recording: 0.1.5 rule 7–15 flips; 0.1.6 2 flips: one 5-minute
Force Charge block (16:20:42–16:25:12, live 24.3c within 2c of the planned
22.7c), Self Use otherwise. With a 0.5c tolerance it was 0 flips but deferred
every charge. 30 tests pass; the recorded
16:43:12 plan is a fixture that 0.1.5 advises Force Charge on.

Rollback: `git checkout 42e0cf0 -- brain5/app` then `brain5/deploy.sh`.

### Update 0.1.9 — 17 December 2026 (overnight reserve)

The battery ran empty at about 02:30 on both 15–16 and 16–17 Dec, and the house
then ran from the grid until morning at 22–28c. 0.1.8's reserve only covered a
run of slots with buy ≥ 30c, so the 22–26c night was never protected: on 16 Dec
the plan sold down to ~5 kWh by 20:00. Rich asked for a better overnight
reserve.

0.1.9 changes only policy: `peak_reserve_buy` 0.30 → 0.20. The evening peak and
the overnight 21–26c run now count as one run, so the plan keeps enough (p90
load) to run the house from the battery until the price drops below 20c in the
morning. It still limits only selling; it never grid-charges to build a
reserve. Replay of 16 Dec 17:00 (`brain5/tools/replay.py`, with Solcast rebuilt
from its own cache): 30c kept 5.0 kWh at 21:00 and ran out overnight; 20c keeps
16.6 kWh at 21:00, 8.8 kWh at 04:00 and 4.8 kWh at 06:00. Planned benefit falls
$3.10 → $2.33 for the day (less evening export). 22c was nearly the same
($2.39) but overnight prices dip to 21c, which would end the run early.

Rollback: set `peak_reserve_buy` back to 0.3 (or `git checkout 3e83377 -- brain5/app`) then `brain5/deploy.sh`.

### Update 0.1.8 — 15 December 2026 (peak reserve)

On 15 Dec (all-day control) Brain5 sold about 24 kWh at 26–35c from 17:05 and
was down to ~9 kWh by 20:00 on a hot night. A replay from HA history showed the
plan was sound: it ran the house from the battery through the peak, then
bought overnight at 22–25c and recharged at 3–8c the next day (+$4.20 vs self
use after wear). But nothing stopped a plan from selling to the floor just
before a late-evening spike.

0.1.8 adds `planner.peak_reserve()`: while the buy price stays at or above
`peak_reserve_buy` (0.30), the plan may not discharge to the grid below
floor + the energy needed to run the house until that high-price run ends,
using the stress forecast (p90 load, p10 solar, EV excluded). Self use is
never limited, so the baseline stays admissible and the reserve never causes
grid charging. On the 15 Dec 17:06 replay it did not bind (4.8 kWh spare vs
~2 kWh needed). 37 tests pass.

Rollback: `git checkout d296668 -- brain5/app` then `brain5/deploy.sh`.

### Update 0.1.7 — 9 December 2026 (advice hysteresis)

0.1.6 still flipped: `sensor.brain5_mode_held` changed 99 times between 7 Dec
17:17 and 9 Dec 18:00, 69 of them on 9 Dec. A minute-by-minute replay of 9 Dec
05:30–18:10, built from HA history (recorder drops Solcast `detailedForecast`
and the EV limit `max`, so the replay injected their current values), gave 67
changes, close to the 69 live. Two causes:
- **Evening (17:25–18:05):** the optimiser moves energy in 0.25 kWh steps. It
  shifted one step of export between the current partial slot and later ones
  on sub-cent price differences. Over 600 s one step averages 1.5 kW, which
  clears `advice_min_kw`.
- **Midday (10:30–12:40, prices 5.5–9c):** the plan grid-charged in scattered
  5-minute slots, chasing 1–2c gaps. Whether a charging slot fell inside the
  10-minute window, and whether the 2c price guard held, was close to random.

0.1.7 in `planner.advise()` (pure, with the previous advice passed in by `app.py`):
- **Enter** Force only with `advice_min_kwh` (1.0 kWh, four steps) of grid
  charging/discharging in the 600 s window, as well as 1 kW.
- **Stay** in Force while the plan still does that move at `advice_hold_min_kw`
  (0.5 kW) over `advice_hold_window_s` (3600 s), within
  `advice_hold_price_tolerance` (4c).
- **Minimum hold** of `advice_min_hold_s` (900 s): in that time, Force stays
  while the plan makes that move anywhere in the hour at a price within 4c. A
  price spike still ends it at once (replay 16:01). Entering Force is never delayed.
- The hold state is in memory only; a restart starts with no hold.

Replay of 9 Dec: 67 → 11 changes. They are Force Charge blocks 11:16–11:28,
11:41–12:39, 13:31–15:31 (pre-peak charging at 9–12c before a 36–39c peak), and
16:00–16:18 (one spike exit), then Force Discharge from 18:05. 32 tests pass,
including the 17:33 single-step fixture.

Rollback: `git checkout 36e7c7f -- brain5/app` then `brain5/deploy.sh`.

### Update 0.1.5 — 7 December 2026 (advice flapping near price boundaries)

In phase 0, `sensor.brain5_mode_held` flipped Force <-> Self Use every 1–4
minutes (about 40 flips on the 6 Dec evening peak, about 50 from 09:30 to 13:25
on 7 Dec). The first plan slot ends at the next five-minute price boundary, so it
shrinks each cycle. In its last minute or so the plan was indifferent between
acting now and a moment later (and a 9.9 kW minute is under one 0.25 kWh energy
step), so that slot often came out idle and the advice dropped to Self Use.

0.1.5 decides `advisory_mode` and `advisory_battery_kw` from at least
`advice_min_window_s` (policy, 120 s) of the plan: the first slot plus
following slots until 120 s is covered. Slots of 120 s or more decide alone, as
before. The plan itself is unchanged.

- Repository validation: 28 tests pass. The new test (Force Charge and Force
  Discharge held from 290 s down to 5 s before a boundary) fails against 0.1.4.
- Power limits corrected from 14 days of meter data: `export_kw` 5.0 -> 9.6
  (daily export peaks about 9.6 kW; inverter export limit 30 kW), `charge_kw`
  and `discharge_kw` 9.9 -> 10.8 (battery peaks 10.89 kW charge and 10.85 kW
  discharge most days; BMS 50 A). `inverter_kw` stays 9.9. Brain4 needs no
  change: its 9.9 kW is the inverter force-charge setpoint, capped at 9.9 by
  `number.fox_force_charge_power`.
- Score the archive by `version`: 0.1.5 advice differs from 0.1.4 in the last
  two minutes of each interval.

Deployed 2026-12-07 14:17 with `brain5/deploy.sh` (tests, copy over the NUC ->
HA hop with hash check, Supervisor store reload + update). First live cycle:
version 0.1.5, observing, Force Charge at 10.39 kW.

Rollback: restore `planner.py`, `policy.json`, `app.py` and `config.json` from the 0.1.4
commit (9f9f1af) to `/addons/brain5_shadow`, reload the store and rebuild only
this app.

### Access notes from the 0.1.0 installation

Local status and HTML endpoints returned HTTP 200. Direct connector proxy access
returned the expected 403 because its network origin is not Supervisor ingress;
the restriction was not relaxed. This Mac's Chrome could not reach the HA
hostname, and a separate automated ingress-session probe lacked a required user
ID. End-to-end browser ingress/visual QA is therefore still pending from a
normal signed-in HA session. This does not prevent the independent worker from
collecting evidence. The native installation Test Case records this limit.
