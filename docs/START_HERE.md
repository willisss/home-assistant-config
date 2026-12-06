# START HERE — Brain4 / EV work handoff

**Written 2026-07-20 18:15 AEST; operational posture refreshed 2026-09-07
20:01 AEST.** Single entry point for anyone (human or AI) picking this up cold.
Historical sections retain their dated evidence; for live posture, use the
refresh below and then the explicitly current documents in §2.

**Live copy:** `/config/docs/START_HERE.md` on the HA box.
**Repo copy:** `docs/START_HERE.md` in `~/HomeAssistant`
(github `willisss/home-assistant-workspace`, private). Both must be kept
byte-identical; `config/scripts/brain4_documentation_audit.py` enforces this for
the current Brain4 document set.

---

## 0. What this system is

A Home Assistant battery-arbitrage controller ("Brain4") for a FoxESS 40.32 kWh
battery + ~13 kW solar + Tesla, on Amber Electric wholesale pricing (Brisbane).
Brain4 decides the inverter work mode (`select.fox_work_mode`) every cycle. A
separate guard decides EV charging.

**Brain4 is the ONLY writer of `select.fox_work_mode`.** Verify with
`grep -c fox_work_mode /config/automations.yaml` → must be `0`.

### Live posture refresh — 2026-09-07 20:01 AEST

This was a read-only live check; it changed no controller setting, helper,
automation, or actuator.

- Brain4 was armed, in `Auto`, with shadow mode `off`, and applied `Self Use`.
- Operational inputs were fresh. The active Amber prices were 37c import / 11c
  feed-in, battery SoC was about 66%, and the bridge was `SURPLUS` by 18.18 kWh.
- All eight scorecard components were healthy; the ledger was 4.7 minutes old.
  The active overnight-load source was `shadow_decontaminated`.
- A protected automatic partial backup from 05:07 AEST exists and includes Home
  Assistant and MariaDB. Its presence is backup evidence, not a restore test.
- The EV current ceiling is **dynamic**: both live clamps read
  `number.eva_charge_current`'s reported maximum. It was 32 A at this snapshot;
  12 A is only the missing-attribute fallback and a historical prior limit.

Do not infer health from an unchanged `last_updated` on a template sensor such
as `brain4_data_fresh`: Home Assistant leaves it unchanged when its state and
attributes remain identical. Inspect its governed source timestamps instead.

---

## 1. How to access it (do this first)

```bash
ssh hassio@192.168.1.9              # key auth, passwordless sudo
```

Lands in the **SSH addon container**, not HA core. `/config` is root-owned: read
with `sudo`, write with `sudo tee`.

**REST API** (from the SSH box):
```bash
source /etc/profile.d/homeassistant.sh     # SUPERVISOR_TOKEN is NOT set otherwise
curl -s -H "Authorization: Bearer $SUPERVISOR_TOKEN" http://supervisor/core/api/states/<entity>
```

**Recorder DB** (best for history/forensics):
```bash
PW=$(sudo awk '/brain4_recorder_db_password/{gsub(/"/,"",$2); print $2}' /config/secrets.yaml)
mysql -h core-mariadb -u homeassistant -p"$PW" homeassistant
```
Server TZ is **AEST** — `FROM_UNIXTIME()` already returns local time, never add
`CONVERT_TZ`. States retained ~30 days; long-term statistics back to Dec 2025.

**Python with DB access** (for real analysis) runs inside the core container:
```bash
sudo docker exec -i homeassistant python3 -    # has MySQLdb, requests, yaml
```

**⚠️ `/config/home-assistant.log` DOES NOT EXIST.** Logs are only in
`sudo docker logs homeassistant`. A grep against that path returns empty and looks
like "no errors" — it proves nothing.

---

## 2. Read the docs in this order

| # | file | what it is |
|---|---|---|
| 0 | `docs/brain_v4/CURRENT_MODEL.md` | **start here for model comprehension.** Concise current inputs → decisions → outputs → shadows. |
| 1 | `docs/brain_v4/CURRENT_STATE.md` | **canonical.** System state, tuning knobs, decision model, known defects. §5.1/§5.2 are the important recent ones. |
| 2 | `docs/brain_v4/BRAIN4_INTERFACE.md` | **complete interface contract.** Function ownership, inputs, outputs, side effects, failure direction and exact entity surface. |
| 3 | `docs/brain_v4/OPERATING_RUNBOOK.md` | **traps that have bitten this system.** Read before changing anything. |
| 4 | `docs/brain_v4/HELPER_INVENTORY.md` | machine-checked inventory of all mutable `brain4_*` helpers. |
| 5 | `docs/brain_v4/ev-amperage-modulation-design.md` | the EV work: design, evidence, phase table E1–E6. |
| 6 | `docs/brain_v4/brain4.1-tranche-cost-basis-design.md` | per-parcel cost basis (shadow). |
| 7 | `docs/brain_v4/solar-sufficiency-shadow-design.md` | calibrated solar shortfall / cheap-midday insurance shadow and future integration contract. |
| 8 | `docs/brain_v4/insurance-decision-shadow-design.md` | persistent/hysteretic insurance decision and guarded <=3c exact-ranked live canary contract. |
| 9 | `docs/brain_v4/shadow-scorecard-design.md` | unified calibration, maturity, EV divergence and work-mode audit evidence. |
| 10 | `docs/brain_v4/ev-reserve-recovery-shadow-design.md` | live isolated 35% -> 50% ranked EV recovery shadow, replay evidence, blockers and future integration contract. |
| 11 | `docs/brain_v4/step6a-final-promotion-review-20260801.md` | **FINAL STEP 6a DECISION: FAIL.** Current v3 and isolated shadows pass safety review, but the cutover is absent, the new renderer tests synthetic snippets and the scope audit false-passes a recursively included consumer. |
| 12 | `docs/brain_v4/step6a-scope-audit-response-re-review-20260731.md` | Prior audit-response review and the findings addressed by commits `86a0162` and `cb76c8f`. |
| 13 | `docs/brain_v4/step6a-pricing-only-scope-contract-re-review-20260731.md` | Predecessor scope/contract review and the findings addressed by commit `d04683f`. |
| 14 | `docs/brain_v4/step6a-pricing-only-re-review-20260731.md` | Earlier pricing-only review and the findings addressed by commit `557f9db`. |
| 15 | `docs/brain_v4/pending-improvements-re-review-20260731.md` | Earlier whole-path review and the full-July `BRIDGE_SHORT` counterexample. |
| 16 | **`config/docs/session_logs/`** | chronological change record; newest file is newest work. One log per change. |

> **⚠️ Session logs live in the MIRROR tree, not the canonical one.** In the repo
> they are at **`config/docs/session_logs/`** (229 files at the 2026-09-07
> refresh), mirroring
> **`/config/docs/session_logs/`** on the live box. `repo/docs/session_logs/` is
> **not** their home — it holds a single stray file from June 2026 and should be
> ignored. This is expected, not drift: session logs are written on the box and
> arrive in the repo via `sync-ha-down.sh`, which only populates `config/`.

**Protocol:** every change to this system needs a session log at
`/config/docs/session_logs/YYYYMMDD_HHMMSS_aest__session_log__<scope>.md`.

**Two doc trees exist and have diverged before.** `repo/docs/` is canonical and
hand-maintained. `repo/config/docs/` is the rsync mirror of the live box.
`scripts/sync-ha-down.sh` only pulls **down** into `config/`, so editing
`repo/docs/` does NOT reach the box — push it up explicitly, then re-verify by md5.

---

## 3. Current state — what is live, shadow, or designed

### Battery side (Brain4)

| item | state |
|---|---|
| Brain4 arbitrage controller | **LIVE**, healthy, sole writer of work mode. Grid-cap apply safety corrected 2026-07-23: battery-supported site load is now included, invalid/insufficient headroom refuses Force Charge entry, and stale data can return an active force mode to Self Use. |
| Tranche cost-basis ledger | **SHADOW** (`sensor.brain4_ledger`). A read-only 30-day Recorder replay validated the engine but found **0 replacement-aware sell opportunities**. Do not flip DECISION 2; retain the live soak and review the value case below. |
| Overnight load model (Phase B) | **PROMOTED LIVE 2026-07-24** (Step 3 cutover). `sensor.brain4_overnight_required_kwh`'s load term reads `sensor.brain4_shadow_overnight_load` gated on `ev_subtracted == true`, with an unconditional fallback to the old sawtooth-mean formula. Check the `load_source` attribute (`shadow_decontaminated` / `fallback_sawtooth_mean`) for which path is active — not this table. The `brain4_shadow_overnight_*` entity IDs are retained from its shadow era. |
| Statistical outlooks | **SHADOW** (`sensor.brain4_*_likelihood_shadow` / `_distribution_shadow`). Analytical consumers only; no live decision/actuator consumer. |
| Solar sufficiency / midday insurance | **GUARDED LIVE CANARY INPUT 2026-07-24** (`sensor.brain4_solar_sufficiency_shadow` -> insurance decision -> canary request). The analytical source cannot write; the explicitly enabled request can ask Brain4 for Force Charge only inside an exact ranked interval at <=3c/kWh and below the lower of model target or 55% SoC. |
| Insurance charge decision | **GUARDED LIVE CANARY INPUT 2026-07-24** (`sensor.brain4_insurance_decision_shadow`). Recorder-persistent latch, exact interval plan and physical caps. Its package has no actuator; Brain4/apply retain the decision and sole-writer path. |
| Unified shadow scorecard | **SHADOW OBSERVABILITY** (`sensor.brain4_shadow_scorecard`). SELECT-only calibration/maturity/control-audit evidence; no consumer. |
| Replacement price (Step 6a) | **⛔ RETIRED 2026-08-01, not promoted.** v3 `sensor.brain4_expected_replacement_price` remains live indefinitely. Closed after six review rounds: median value +0.0003/kWh on a sell path that has never traded. **The finding that survives — read before touching the bridge horizon — is the 2026-07-17 counterexample in `step6a-retirement-decision-20260801.md`.** Shadow entities pending removal (retirement doc §4.1). |
| Self-fund sell target | **SHADOW** (`sensor.brain4_self_fund_shadow`, 2026-07-30). "Sell spare capacity to cover today's grid cost" — a looser sell test than the live replacement-risk gate. Day-zero; not in the scorecard. |
| Paired carry economics | **V5 DESIGN PASS; OFFLINE ENGINE REVIEW REPAIRS COMPLETE; NOT DEPLOYED** (`paired-carry-engine-review-fixes-20260807.md`). The independent re-review passed after the two P1 repairs; 28 fixture groups now pass **168 assertions**. The frozen replay remains 100 price / 44 freshness-correct solar / 43 fully-cheap / 2 grid-volume, explicitly an upper-bound screen. The causal branch fails closed on three active evidence gaps; the taper contract has two separate unresolved design defects. No package, helper, entity, state file, decision consumer or actuator exists; the bridge remains a hard sell dependency. |
| EV overnight reservation (Phase C) | **BROKEN.** E5 prerequisite is now satisfied; keep the repair behind Phase B validation and the first clean EV-control soak. |

### EV side

| phase | state |
|---|---|
| E1 freshness-aware sensor fusion | **LIVE** |
| E2 `ev_charge_recommendation` re-homed to package + fused inputs | **LIVE** |
| E2b expected-top-up feedback repair | **LIVE 2026-07-23** — canonical sensor re-homed to `ev_charge_guard.yaml`; the compatibility register is now one-way output and no longer self-latches |
| E3 modulation control law | **PROMOTED LIVE** through `sensor.ev_effective_charge_current`; historic `ev_shadow_*` entity ID retained |
| E4a opportunity sizing | **DONE** (analysis only) |
| E4b capture/soak | **OBSERVATION CONTINUES** — the scorecard has 31 observation days; higher-range dynamic-ceiling behaviour still needs natural-load evidence |
| E5 cutover (actuation) | **LIVE** — amperage-only writer; ceiling independently tracks the hardware-reported maximum (32 A at the 2026-09-07 snapshot) |
| E6 retire `switch.eva_charge` | **LIVE 2026-07-23** — neither controlled nor trusted |
| E7 reserve-recovery policy | **SHADOW LIVE 2026-07-23** — persistent 35% -> 50% ranked 21:00-06:00 observer; no control consumer |
| Laundry interlock | **LIVE** — hardware-reported ceiling at Idle, de-rate to `ev_low_charge_current` (6 A) at Active, and fail closed to 0 A at Heavy/invalid |

`sensor.ev_smart_expected_topup_kwh` is now version controlled and computes from
fused SoC, the current target, reserve and range buffer without reading
`input_number.arb_ev_expected_kwh_today`. Automation `1778457788438` writes that
compatibility register one-way. At the 2026-07-23 cutover it correctly changed
25.9 kWh to 16.8 kWh for 56% -> 80%; Brain4 already applied the same physical
headroom cap, so this repaired stale feedback without changing the 80% policy.

**The car is controlled only through `number.eva_charge_current`, from 0 A
(pause) to its runtime hardware-reported maximum.** `switch.eva_charge` is not
part of control or verification.

---

## 3a. Shadow entity inventory — what runs in parallel and feeds no live control

Eight isolated shadow systems remain live, plus the guarded insurance canary
input. The isolated systems command nothing; the canary can only request a mode
through the existing Brain4/apply single-writer path.

### ⚠️ Naming trap, read this first

**`config/packages/brain4_shadow.yaml` is NOT a shadow.** It contains the **LIVE**
Brain4 decision logic — the name is a fossil from the original cutover. The real
shadows are the sections below.

`input_boolean.brain4_shadow_mode` (currently `off`) is a *kill switch* on the live
controller: `on` = compute but do not actuate.

Also note `brain4_shadow.yaml` holds **twin decision/reason templates** (~lines
1080 and 1200) that must be kept in sync by hand. Standing check:
`grep -c "set ev_protect =" /config/packages/brain4_shadow.yaml` → must be `2`.

### Shadow 1 — overnight load model (Phase B) · `brain4_load_shadow.yaml` — **PROMOTED 2026-07-24, no longer a shadow**

Replaced the broken sawtooth-mean load term and is now **live** via the Step 3
cutover; the `brain4_shadow_overnight_*` entity IDs are historical naming, not a
statement of status (see the naming trap above). Kept in this inventory because
the entities still exist and still read as "shadow". See §4 Thread A.

| entity | meaning |
|---|---|
| `sensor.brain4_shadow_overnight_load` | corrected house load to dawn (median hour-of-day profile from `fox_load_power`) |
| `sensor.brain4_shadow_overnight_required_kwh` | corrected load + safety + the live EV term |
| `sensor.brain4_shadow_overnight_house_only_kwh` | corrected load + safety, EV excluded |
| `sensor.brain4_shadow_overnight_gap_kwh` | shadow gap vs `brain4_overnight_available_kwh` |
| `sensor.brain4_night_window_hours` / `_offset_h` | the real night window from `sun.sun` |

**Watch:** attribute `load_understated_by_kwh` between **17:00–19:00** — that is
where the live model's error is largest. Late at night it shrinks and looks benign.
**Cutover when:** the corrected figure tracks measured overnight drawdown across
2–3 evenings. Engine: `config/scripts/brain4_load_profile.py`.

### Shadow 2 — tranche cost basis (Brain4.1) · `brain4_ledger.yaml`

Per-parcel cost tracking to replace the single blended average.

| entity | meaning |
|---|---|
| `sensor.brain4_ledger` | tranche count; attributes carry cheapest/dearest/blended |
| `sensor.brain4_ledger_age` | minutes since last engine write — **staleness detector** |
| `sensor.brain4_shadow_cheapest_cost` | cheapest parcel $/kWh |
| `sensor.brain4_shadow_required_sell_price` | sell bar under cheapest-tranche vs the live blended bar |

**⚠️ The live 3–5 day shadow period RESTARTED 19 Jul**, because the tick was found
dead for two days (a folded-scalar Jinja bug glued two CLI args together). While
dead it sat at `tranche_count: 1`, where the model was degenerate.

**Read-only replay result, 20 Jul:** `scripts/brain4_ledger_replay.py` replayed all
30 retained Recorder days (10,469 ticks) and benchmarked exactly against 273 live
ledger observations: 0 kWh maximum magnitude error, 100% tranche-count agreement,
and only $0.00001/kWh maximum rounding error. The engine stayed within 17 tranches
and the starting seed fully washed out within a 3-day replay.

That validates the algorithm, **not cutover value**: 4,622 five-minute intervals
cleared the tranche cost bar while failing the blended bar, but **zero** also
cleared the corrected replacement-cost gate. The closest was still short by
$0.002159/kWh. The historically reconstructed ledger also differs materially from
the live migration shadow (1.913c vs 6.037c blended at the comparison point),
because the live ledger missed two days and still carried its migration seed.
**Do not flip DECISION 2.** Keep the live soak running; there is no evidence-based
reason to accelerate a cutover that would have changed zero observed decisions.
Sanity check remains `tranche_count > 1` and `ledger_age` small. Engine:
`config/scripts/brain4_ledger.py`; replay: `scripts/brain4_ledger_replay.py`.

### Promoted EV amperage modulation (E3/E5) · `ev_modulation_shadow.yaml`

| entity | meaning |
|---|---|
| `sensor.ev_shadow_target_amps` | live control-law target (0–runtime hardware maximum); historic name retained; `branch` names the decision |
| `sensor.ev_shadow_solar_surplus_kw` | surplus available without discharging the home battery |
| `sensor.ev_shadow_divergence_a` | legacy parity diagnostic; normally zero now that the law is promoted |
| `input_number.ev_min_amps` | 1 A (1–4 A confirmed by Rich) |
| `input_number.ev_volts_per_amp` | 230, calibration; fails high so draw under-shoots |

`sensor.ev_effective_charge_current` is the single deliberate consumer of the
historic shadow target. The only actuator consumer is automation
`1778531474733`; it independently clamps again at the runtime hardware maximum and writes only
`number.eva_charge_current`.

### Shadow 4 — statistical outlooks · `brain4_statistical_shadows.yaml`

| entity | meaning |
|---|---|
| `sensor.brain4_load_distribution_shadow` | P10/P50/P90 energy for the real upcoming night window; season/day-type/recency weighted with a light BOM match |
| `sensor.brain4_price_likelihood_shadow` | 24h cheap-buy and profitable-sell probabilities from weighted actuals plus calibrated Amber forecast |
| `sensor.brain4_statistical_outlook_shadow` | compact presentation state; explicitly reports `feeds_brain4_decisions: false` |

The price archive had only **4 distinct calibration days** at first live run, so
price confidence correctly starts at `building`. The load P90 is whole-site and
includes historical EV sessions; do not combine it with a separate EV reserve.
Design, evidence and promotion gates:
`docs/brain_v4/statistical-shadow-design.md`.

### Shadow 5 — solar sufficiency / midday insurance · `brain4_solar_sufficiency_shadow.yaml`

| entity | meaning |
|---|---|
| `sensor.brain4_solar_sufficiency_shadow` | calibrated probability that remaining solar, daylight load, battery energy and coming-night load leave a dawn shortfall |
| `sensor.brain4_midday_insurance_shadow` | conservative grid kWh/target SoC that would insure the deficit in a cheap ranked midday slot |
| `automation.brain4_shadow_archive_solcast_curve_30_min` | appends Solcast half-hour curves to the isolated `brain4_solar_forecast_archive` table |

The analytical engine is SQL SELECT-only and has no HA token. The archive writer
only creates/appends its own custom table. The first 29-day calibration found
actual/prior-day forecast capture P10/P50/P90 of 0.534/0.692/0.815, so the
headline forecast is not accepted uncalibrated. During daylight, inspect
`daylight_end_source`: Recorder may omit `sun.sun.next_setting`, in which case
the engine safely uses the end of the final positive Solcast slot. Full model,
evidence, promotion
metrics and future-Brain integration sequence:
`docs/brain_v4/solar-sufficiency-shadow-design.md`.

The source model's presentation-only `insurance_action` still uses the retired
ranked surface and is not a live signal. The guarded canary instead consumes the
repaired decision plan plus `binary_sensor.brain4_ranked_shadow_in_buy`.

### Guarded canary 6 — insurance charge decision · `brain4_insurance_decision_shadow.yaml`

| entity | meaning |
|---|---|
| `sensor.brain4_insurance_decision_shadow` | SELECT-only persistent decision input: proposed/planned grid kWh, target SoC, exact ranked slots and timing |
| `binary_sensor.brain4_insurance_canary_charge_request` | fail-closed request consumed by the twin Brain4 decision/reason templates |
| `input_boolean.brain4_insurance_canary_enabled` | explicit canary arm; restart default is off |
| `input_number.brain4_insurance_canary_price_ceiling` | independent hard price cap; 0.03 $/kWh |
| `input_number.brain4_insurance_canary_max_target_soc` | independent hard SoC cap; 55% |

The decision shadow consumes only recorded analytical/telemetry states and runs
SELECT-only SQL. Its latch survives same-day restarts through its previous
Recorder attributes and resets across the Brisbane date boundary. Entry requires
two consecutive scans at or above 40% risk with at
least 1.0 kWh recommended; release requires two scans at or below 20% risk, at
or below 0.5 kWh, or at target. Stale/error/low-confidence data cannot propose
charging. Exact mixed-duration slots come from `sensor.brain4_ranked_shadow`.
The request additionally requires the freshness-enforcing buy binary, current
price <=3c, 09:00-16:00 containment and SoC below the capped target. The package
defines no automation/action: Brain4 remains the decision owner and
`brain4_apply.yaml` remains the only inverter writer. Full contract:
`docs/brain_v4/insurance-decision-shadow-design.md`.

EV coordination is downstream: while Brain4 is in Force Charge, the EV law
requests up to the runtime hardware maximum at Idle or 6 A at Active;
Heavy/invalid laundry yields 0 A. The
battery-aware apply calculation gives the inverter only the remaining safe
headroom inside the 10 kW site envelope. The 55% helper caps the insurance
request, not every existing Brain4 branch: if the EV is still physically drawing
at <=6c after that request drops, `EV_PROTECT_GRID_FEED` may independently keep
Force Charge active to avoid draining the house battery.

### Shadow 7 — unified scorecard · `brain4_shadow_scorecard.yaml`

| entity | meaning |
|---|---|
| `sensor.brain4_shadow_scorecard` | eight-component health/age including ranked scheduling and EV recovery, completed-window calibration, EV divergence, ledger health and 24-hour work-mode audit |

The scorecard engine is Recorder SELECT-only, has no HA token, and is not consumed
by any controller. Its `status` is `degraded`, `attention`, `building`, or
`observing`; even `observing` is evidence readiness, not permission to cut over.
Use `attention_reasons` and `maturity_blockers` before reading the detailed
metrics. Full definitions and future-Brain review sequence:
`docs/brain_v4/shadow-scorecard-design.md`.

From 20:53 AEST on 2026-07-23 the scorecard explicitly observes
`sensor.brain4_ranked_shadow` and `sensor.ev_reserve_recovery_shadow`. The first
expanded run was `building` with 8/8 components healthy. Ranked maturity begins
at zero completed days; EV recovery begins at one observation day and zero
natural episodes. Its default 06:00 deadline and unavailable source coordinator
are maturity blockers, not infrastructure failures.

At 20:59 the Tesla Fleet-backed location and charge-current entities became
`unavailable`. Recovery correctly failed closed with `location_invalid` and
0 A; a 21:02 scorecard refresh changed the headline to `attention` with
`ev_recovery_inputs_unhealthy` while retaining 8/8 component infrastructure
health. This is the intended distinction between a working observer and an
unhealthy current input.

### Shadow 8 — ranked buy/sell window engine · `brain4_ranked_shadow.yaml` (2026-07-23)

The Step 4 replacement for the never-asserting incumbent ranked windows.
Stateful engine (`config/scripts/brain4_ranked_engine.py` + atomic
`/config/brain4_ranked_state.json`): exact 5/30-min interval parsing from true
`start_time`/`end_time`, current interval merged from the price sensor's own
attributes, Brisbane day-anchored minute budget (rank_slots × 30) with
persisted spent-minutes, tie rule (cheaper, or equal-and-earlier), hard budget
stop at B, price-exit margin (2c) and 20-min hold/refractory time hysteresis —
the last three each earned by a failed 30-day replay iteration.

| entity | meaning |
|---|---|
| `sensor.brain4_ranked_shadow` | engine output; attrs carry buy/sell blocks, schedule, budget/spent, status/reason |
| `binary_sensor.brain4_ranked_shadow_in_buy` | freshness-enforcing surface: engine says in-window AND generated_ts ≤ 120 s old AND now inside the evaluated interval |
| `binary_sensor.brain4_ranked_shadow_in_sell` | same, **advisory-only** until Step 6c approval |

Oracle tests: `docs/brain_v4/Ground-Up-Model/tests/test_brain4_ranked_engine.py`
(44 checks). Replay: `scripts/ranked_window_replay.py` — 31 days, acceptance
PASS (0 budget / 0 zero-day / 0 transition violations; counterfactual ≈536 buy
minutes ≈ 47 kWh at median 3–10c; **0 sell minutes** — independent confirmation
no profitable sell existed). **Soak gate for Step 6b:** ≥3 complete local days
from 2026-07-24 including one eligible and one zero-eligible day.
The buy-side freshness binary is also consumed by the guarded insurance canary.
The sell side remains advisory-only. Recovery comparison and scorecard remain
analytical and cannot command Brain4, the inverter or the EV.

### Shadow 9 — EV reserve recovery · `ev_reserve_recovery_shadow.yaml` (2026-07-23)

The isolated policy in
`docs/brain_v4/ev-reserve-recovery-shadow-design.md` is now deployed as
`sensor.ev_reserve_recovery_shadow`. It uses a Recorder-restored two-scan latch,
a 35% entry / 50% recovery target, an immediate <=20% / 25% anti-stranding tier,
and cheapest sufficient exact Amber intervals between 21:00 and 06:00.
The script is SELECT-only, has no HA token and emits JSON only; its package has
one 15-minute `command_line` sensor and no automation, action, target or helper.
It explicitly reports `shadow_only: true`, `feeds_ev_control: false`,
`feeds_brain4_decisions: false` and `actuation_path: none`.

The planner parses raw exact Amber 5/30-minute boundaries; it does not use the
defective incumbent `sensor.brain4_ranked_buy_window` or the soaking replacement
as a capacity source. A 30-night replay succeeded in reaching the simulated
target on 30/30 complete forecasts, with a median realised energy cost of
AUD 2.04 and median missed-cheaper regret of AUD 0.042. Two retained <=35% plug
arrivals were covered, but one car departed before the overnight plan could
complete. Ten nights also exceeded their selected forecast price ceiling in
actual settlement data. Those are calibration/promotion findings, not failures
of the inert shadow.

At first live verification the car was already 56%, so the shadow correctly
reported `target_reached`, zero recovery kWh/current and a restored state. The
source coordinator is deliberately not ready, which is a hard blocker:
`would_charge_now: false` and `would_command_amps: 0`. Never connect this result
straight to the live current writer. A future cutover still needs departure-aware
scheduling, branch-target migration, the commissioned circuit/laundry policy,
and a site coordinator that proves source and combined grid headroom.
The unified scorecard is now the one expected analytical consumer and exposes
these blockers without feeding any controller.

### Shadow 10 — Step 6a replacement price · ⛔ RETIRED 2026-08-01 (removal pending)

`sensor.brain4_replacement_v4_shadow` — the **Jinja** minute-weighted
replacement price with a union-of-clipped-intervals coverage gate. This is the
implementation that would go live. `sensor.brain4_replacement_shadow` (+ `_age`)
is a `command_line` Python surface of the same algorithm, kept as the reference
for parity checking; the reference engine
`/config/scripts/brain4_replacement_engine.py` is pure and carries 139
mutation-verified oracle tests.

The live sell bar still reads the v3 template
`sensor.brain4_expected_replacement_price`. Nothing is repointed.

v3 takes an *unweighted* mean across mixed 5- and 30-minute Amber slots, has no
coverage gate, does not de-duplicate overlaps, and treats `nem_date` (interval
END) as the slot position. 30-day replay: `coverage_ok` 1458/1458, price delta
median +0.0003 (balanced both ways), 7.8% of snapshots flip a 30c sell decision.

**Pricing-only shadow: safe; final promotion decision `FAIL`.** Root
`configuration.yaml` is now scanned and paths are de-duplicated, but the intended
two-file/three-consumer cutover is still absent. The new rendered proof constructs
synthetic gate/outcome snippets instead of rendering the actual decision, reason
and risk templates, and the scope audit false-passes a consumer reached through
a file include nested inside another included file. Read
`docs/brain_v4/step6a-final-promotion-review-20260801.md`.

**⛔ Whole-path cutover is blocked by reproduced bridge behaviour.**
The latest full-July widened replay covered 1,470 samples and 27 natural
`BRIDGE_SHORT` Force Charge samples. At 2026-07-17 13:01 AEST the new
current-interval semantics changed the horizon 24 h → 0 h, bridge required
79.5 → 1.5 kWh, gap +20.0 → −14.5 kWh and status `SHORT` → `SURPLUS`.
Keep replacement refill-start timing separate from bridge recovery/survival
timing until this case and all 27 episodes retain the recovery request. Read
`docs/brain_v4/pending-improvements-re-review-20260731.md`.

### Shadow 11 — self-fund sell target · `brain4_self_fund_shadow.yaml` (2026-07-30)

`sensor.brain4_self_fund_shadow` — estimates whether **gross export revenue**
from spare capacity in the ranked sell schedule could equal today's net grid
cost. It does not subtract tranche acquisition cost, efficiency, friction or
replacement policy and is explicitly **not evidence of profitability**. States:
`covered` / `achievable` / `short_$X.XX` / `no_window_left`. Its future
capacity uses a current-price basis that is not reliably conservative; keep it
diagnostic until redesigned.

Caveat: it consumes `brain4_ranked_shadow`'s already-price-sorted `sell.schedule`
rather than scanning every remaining interval itself, so its view of the day is
bounded by the ranked engine's own minute budget. Benign while budget exhaustion
only ever cuts *worse* slots.

**Successor design, not a deployed shadow:**
`docs/brain_v4/paired-carry-shadow-design-20260805.md` is v5 and its independent
closeout (`paired-carry-shadow-design-v5-rereview-20260806.md`, `d6a74fa`)
returned **PASS** with 0 P0 / 0 P1 / 2 non-blocking P2 clarifications. The
pre-build direct screen is now in
`paired-carry-grid-attributed-volume-screen-20260806.md`. It reproduced the 100
observed-price candidates, then found a timestamp defect in the old empirical
screen: the custom archive writes UTC-naive DATETIME values, but the 49/100,
8-day calculation treated them as AEST. Correct UTC plus the 4 kWh/9.9 kW buy-end
contract yields 46/100 solar survivors over 6 days/2 clusters. Forty-three
contiguous proxy buy legs remain fully at or below 20 c/kWh; two reach ≥3.95 kWh
of direct grid-attributed import, both on 2026-07-29. The fixed 4 kWh lot is
therefore possible but sparse: one confirmable date in 19.21 days implies about
38 days to two distinct-date phase-A confirmations if the rate repeats.
The separately authorised offline build is documented in
`paired-carry-engine-implementation-20260806.md`. The pure standard-library
engine and SELECT-only replay harness exist only in the repository; no code was
published to the live box and no package/entity/state file exists. Its
independent review (`paired-carry-engine-implementation-review-20260807.md`)
returned `PASS_WITH_NOTES` with 0 P0 / 2 P1 / 6 P2. The bounded repairs are in
`paired-carry-engine-review-fixes-20260807.md`: scenario schedules now drive
accepted-energy physical propagation, the budget is pinned to the Brisbane buy
day, all inherited anti-churn controls are exercised, and the suite passes 161
assertions. The frozen replay remains 100 price / 44 freshness-correct solar /
43 fully-cheap / two ≥3.95 kWh events. It is explicitly an upper-bound screen;
the as-known branch still returns `insufficient_model_evidence` for five named
gaps, now including the future-fitted Step-3 profile. A short repair re-review
is required before any deployment work.
Until the redesigned bridge exists, legacy bridge data is diagnostic only and
`would_sell` stays dependency-blocked. The offline engine feeds nothing because
it does not exist in Home Assistant configuration.

### Verify isolation at any time

```bash
grep -n "brain4_replacement_v4\|brain4_replacement_shadow\|brain4_replacement_engine" /config/packages/*.yaml /config/automations.yaml | grep -v brain4_replacement
grep -n "brain4_self_fund" /config/packages/*.yaml /config/automations.yaml | grep -v brain4_self_fund_shadow
grep -n "brain4_shadow_overnight\|brain4_night_window" /config/packages/*.yaml | grep -vE 'brain4_load_shadow|brain4_statistical_shadows'
grep -n "ev_shadow_" /config/packages/*.yaml | grep -vE 'ev_modulation_shadow|ev_charge_guard|brain4_shadow_scorecard'
grep -n -E "brain4_(load_distribution|price_likelihood|statistical_outlook)_shadow" /config/automations.yaml /config/packages/*.yaml /config/scripts/*.py | grep -vE 'brain4_statistical_shadows|brain4_solar_sufficiency_shadow|brain4_shadow_scorecard'
grep -n -E "sensor\.brain4_(solar_sufficiency|midday_insurance)_shadow" /config/packages/*.yaml /config/scripts/*.py | grep -vE 'brain4_solar_sufficiency_shadow|brain4_insurance_decision_shadow|brain4_shadow_scorecard'
grep -n "sensor.brain4_insurance_decision_shadow" /config/automations.yaml /config/packages/*.yaml /config/scripts/*.py | grep -vE 'brain4_insurance_decision_shadow|brain4_shadow_scorecard'
grep -R -n "sensor.brain4_shadow_scorecard" /config/automations.yaml /config/packages/*.yaml | grep -v brain4_shadow_scorecard
grep -n "sensor.ev_reserve_recovery_shadow" /config/automations.yaml /config/packages/*.yaml /config/scripts/*.py | grep -vE '/config/scripts/(ev_reserve_recovery_shadow|brain4_shadow_scorecard)\.py'
grep -n -E "select\.fox_work_mode|number\.eva_charge_current|number\.fox_force_charge_power|select_option|set_value|service:|action:|target:" /config/packages/ev_reserve_recovery_shadow.yaml /config/scripts/ev_reserve_recovery_shadow.py
grep -rn "sensor.brain4_ranked_shadow" /config/packages/*.yaml /config/automations.yaml /config/scripts/*.py | grep -vE 'brain4_ranked_shadow.yaml|brain4_ranked_engine.py|ev_reserve_recovery_shadow.py|brain4_shadow_scorecard.py'
grep -rn "brain4_ranked_state" /config/packages/*.yaml | grep -v brain4_ranked_shadow.yaml
```
All must return **nothing**. If any returns a hit, a shadow has become live and
that was not intended. The `ev_shadow_` allow-list includes `ev_charge_guard`
because the historic E3 target is deliberately live after E5; any other consumer
is unexpected. The recovery and ranked greps allow only their own implementation,
their documented comparison relationship and the unified scorecard. The second
recovery grep proves its own files contain no actuator or Home Assistant service
surface.

---

## 4. The open work threads

### Thread A — Phase B: overnight load model (UNBLOCKED, larger money)

The live term `brain4_overnight_required_kwh` is wrong two ways:

1. **Sawtooth mean.** `house_overnight_energy_avg_7d` is a `statistics` mean over
   `sensor.house_energy_night`, a **utility_meter that resets daily**. Averaging a
   resetting counter gives ~half the true total (reads 5.5 kWh; the meter's own
   `last_period` is 8.0).
2. **Flat rate vs a front-loaded profile.** True load runs ~1.45 kW at 17:00 and
   ~0.38 kW after midnight, but one flat number is scaled linearly by
   `min(hrs/10, 1)`. **The error changes sign** — understates ~2–3 kWh in early
   evening, overstates ~1.5 kWh after 21:00.

Corrected shadow is running: `sensor.brain4_shadow_overnight_load` (median
hour-of-day profile from `sensor.fox_load_power`, integrated over the real night
window from `sun.sun`). Compare against the live term, especially **17:00–19:00**
where the error is largest. Cut over when satisfied.

**⚠️ Do not remove the EV reservation term (Phase C) before Phase B.** Late
evening both errors inflate; early evening the EV phantom partly offsets a
genuine understatement, so removing it alone can under-provision into a 37c
peak. The 2026-07-23 expected-top-up feedback repair did not remove this term;
it only made its compatibility value honest, while the existing live Brain4
headroom cap preserved the same effective reservation.

### Thread B — EV modulation

Proven on the car 2026-07-20: **1–15 A is a complete control surface**, **0 A is a
clean pause that keeps the charging session alive**, and **resume from 0 A takes
~30 s with no switch toggle**. Full evidence in design doc §2.

Justification (design doc §1): **98% of solar surplus sits below the binary
controller's single 3.45 kW step** — 6.05 kWh/day. Binary control must either
export ~6 kWh/day of free solar or pull 6.68 kWh/day (~$610/yr) from the home
battery. Modulation does neither.

E5/E6 went live on 2026-07-23 with a conservative **12 A site-safety ceiling**
after the car reported voltage-drop alerts on the existing circuit. The next
concrete step is the first supervised home plug-in: confirm the plug event clamps
the Tesla's renegotiated 16 A request to 0–12 A and verify with TeslaMate actual
current plus Fox load/voltage. A read-only voltage shadow is now live:
`sensor.eva_teslamate_charger_voltage`,
`sensor.ev_circuit_voltage_drop_shadow`, and
`binary_sensor.ev_voltage_sag_shadow`. It flags <210 V at the car or >10 V
Fox-to-car drop only during a valid >=5 A charge sample; it does not derate or
stop charging. Then collect clean post-cutover days.

### Thread C — statistical outlook soak

Leave the new load-distribution and price-likelihood entities isolated. Accumulate
at least 30 distinct Amber calibration days, then score probability calibration
and P10/P90 coverage. No decision integration is implied by a healthy sensor.

### Thread D — scorecard-guided review

Use `sensor.brain4_shadow_scorecard` to identify the next evidence gap, then work
in the owning shadow. On its first run the infrastructure was 5/5 healthy, but
load and price had only one completed outcome each. It also preserved three
unaudited work-mode transitions for investigation; these age out after 24 hours.
The expanded 2026-07-23 run was 8/8 healthy and adds ranked soak plus recovery
episode/departure/source evidence. Do not react to immature percentages or use
the headline state as cutover authority.

### Thread E — EV reserve-recovery shadow (live observer, blocked from promotion)

Leave `sensor.ev_reserve_recovery_shadow` isolated and collect real episodes.
Its 39-check oracle suite covers exact mixed-duration intervals, persistence
across midnight, truncated horizons, laundry, TeslaMate/fused-input failures,
target separation, 16 A renegotiation and source coordination. The replay
established the price shape but found one of two <=35% arrivals left before the
overnight plan could finish, so a trustworthy departure/deadline contract is
required before live use. Source coordination remains deliberately false and is
a second hard blocker. The existing live 55% -> 80% override is unchanged.

---

## 5. Why E4b is blocked until ~27 July

The control law needs a trustworthy plug signal. TeslaMate was only wired on
17 Jul, so `binary_sensor.ev_plugged_fused` / `sensor.ev_soc_fused` have **2.9
days** of history. E4b wants ≥1 week.

Worse, **2026-07-20 is contaminated** — the car was force-charged, the guard was
disabled twice, and amperage was driven manually for testing.

**Please avoid perturbing the car before ~27 Jul**, or keep any tests contiguous so
contaminated days are easy to exclude. Every quiet day from here adds a clean day.

Do NOT substitute the raw `binary_sensor.eva_charge_cable` to get a longer window —
that is precisely the sensor proven unreliable (it mis-predicted 7 of 12 plugged
nights, and has only 73 transitions in 30 days).

---

## 6. Traps that will bite you

Full list in `OPERATING_RUNBOOK.md`. The ones that cost the most time today:

1. **Validate models against PHYSICAL TRUTH, not derived sensors.** The physical
   truths here are **SoC drawdown** (`fox_battery_soc` × 40.32) and the **native
   energy meters** (`fox_load_energy_today`). A load model was built on
   `sensor.fox_home_load_power` and then "validated" against that same sensor —
   agreeing to 0.6% while both were wrong by ~2x.
2. **`sensor.fox_home_load_power` over-reads by ~273 W**, because it is
   `pv + grid + fox_invbatpower` and `fox_invbatpower` over-reports discharge by a
   constant ~276 W. **Prefer `sensor.fox_load_power` (native, +87 W).** Consumer
   map in CURRENT_STATE §5.2.
3. **`switch.eva_charge` is NOT trustworthy** — it read `off` while the car drew
   12 A. Control by `number.eva_charge_current`; verify by measured
   `sensor.fox_load_power` delta.
4. **A failing `shell_command` returns success and logs nothing.** Verify by the
   output artifact's mtime, never by the service call returning cleanly.
5. **Never put multi-line Jinja in a folded (`>`/`>-`) `command:` scalar.**
   More-indented lines keep their newlines and the sensor silently produces
   nothing. `/api/template` will not reveal it (that endpoint strips).
6. **A fallback default that is a VALID value hides the failure it exists for.**
   Use impossible sentinels (`-1`) plus an `availability:` template.
7. **A negative grep is only evidence if the grep can find a positive.** Include a
   control. Two empty results nearly became wrong conclusions today.
8. **`initial:` on an `input_number` disables state restoration** — it resets on
   every restart. Tuning knobs must be edited in YAML, accumulators must carry no
   `initial:`.
9. **`.storage` is not in git.** Back it up before touching. UI-created helpers
   live there, invisible to any grep over `packages/` — map them via
   `core.entity_registry` → `config_entry_id`.
10. **Amber `nem_date` is an interval end here.** Use the explicit
    `start_time`/`end_time` and real 5/30-minute duration. The current ranked
    sensor did not assert once in 30 retained days.
11. **The promoted EV law no longer carries the laundry gate.** Until the
    ordered dedicated circuit is commissioned, check the laundry state before
    accepting a positive EV target. A new recovery shadow must fail closed on
    this condition.

---

## 7. Emergency stop

```
input_select.brain4_manual_override  ->  'Self Use'  or  'Hold'
```
Instant, no reload needed. Restore to `Auto` afterwards. Alternatively
`input_boolean.brain4_controller_armed` → off stops Brain4 writing entirely.

Note `sensor.brain4_decision` is the RAW decision and does NOT reflect the
override — the override is applied downstream in `brain4_apply.yaml`.

---

## 8. Verification discipline (the meta-lesson)

Most real defects found today were invisible from reading code and only appeared
when output was checked against an independent measurement. Before believing any
change works:

- **fault-inject it** (override the input, watch the output, restore)
- **render decision trees across scenarios** before deploying, rather than
  reasoning about branches
- **check the output artifact**, not the return code
- when two sensors disagree, ask **which is event-driven and which polls** before
  deciding who to believe
- run `python3 config/scripts/brain4_documentation_audit.py --write` after an
  entity-reference change, review the generated diff, then run it without
  `--write`; a semantic input/output change also requires a curated update to
  `BRAIN4_INTERFACE.md`
- verify canonical/mirror parity and the live registry after deployment; a
  passing local configuration check does not prove the running host matches

Always inspect `git status` and the latest remote session log before assuming
the repository is clean or synchronized.


## Workspace coordination policy

Read-only inspection is pre-authorized. Before any tracked write, read /config/AGENTS.md and /config/docs/WORKSPACE_COORDINATION.md. The NUC checkout is authoritative: synchronize edits to it, validate, write one remote session log, sync that log to the NUC, commit and push origin/main, then pull the committed state to every connected working mirror before it resumes work.
