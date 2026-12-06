# Step 6a — minute-weighted replacement price + union coverage gate

**Status: SHADOW DEPLOYED, PRICING-ONLY. Promotion approval withheld.**
**Round 1 `PASS_WITH_NOTES` (14:44) — response §12.**
**Round 2 `FAIL` whole-path (16:20) — response §13.**
**Round 3 pricing-only `PASS_WITH_NOTES` (17:13) — response §14.**
**Scope: the replacement PRICE only. `sensor.brain4_hours_until_refill` must NOT
be repointed. Whole-path Step 6a remains `NO-GO`.**
**Date: 2026-07-31. Author: Claude (session), for Rich.**

> **Reviewer: §8 is the authoritative cutover contract; §14 is the latest
> response; §13 carries the proven blocker. §9 is superseded history — do not
> execute it.** Every factual claim is followed by the command that verifies it.

---

## 1. Why this exists

Rich asked to proceed with **Step 6b (ranked BUY)**. Step 6a had never been
deployed — verifiable:

```bash
ssh hassio@192.168.1.9 "sudo grep -n 'coverage_ok\|minute_weight\|union\|clipped' \
  /config/packages/brain4_economics.yaml"
# returns nothing
```

6a is a prerequisite because it carries the per-consumer fail-safe named in the
six-step plan (`~/.claude/plans/logical-giggling-music.md`, §Step 6):

> *"on failure `coverage_ok: false` and per-consumer fail-safe (replacement-risk
> gate blocks selling; `arb_buy_ok` → false; `ev_protect` → false)"*

`arb_buy_ok` is a live buy gate. Wiring ranked BUY first would activate a
grid-charging path with no coverage fail-safe beneath it, on a system where bad
buy logic previously produced 88 kWh of peak imports on the June bill.

---

## 2. Defects in the incumbent v3 template

`sensor.brain4_expected_replacement_price`, `brain4_economics.yaml:760`.

### 2.1 Unweighted mean over mixed-duration slots

v3 averages `per_kwh` across every slot whose `nem_date` lands in the window,
ignoring each slot's duration. Amber mixes 5-minute and 30-minute slots.

Measured live 2026-07-31 13:35 AEST: eleven cheap 5-minute slots were **55 of
180 window minutes but 11 of 16 entries**. The window tail held the evening ramp
(0.32, 0.35), correspondingly under-weighted. v3 returned **0.0964**;
minute-weighted is **0.1259**.

**Economic basis.** A refill happens over *time*. At ~9 kW a 5-minute slot
delivers ~0.75 kWh against a ~22 kWh refill (floor 42% → 98% on 40.32 kWh).
Weighting a 5-minute price equally with a 30-minute price prices energy you
cannot physically buy in that quantity. Minutes are the honest weight.

Verify:
```bash
ssh hassio@192.168.1.9 "source /etc/profile.d/homeassistant.sh; \
  curl -sk -H \"Authorization: Bearer \$SUPERVISOR_TOKEN\" \
  http://supervisor/core/api/states/sensor.amber_general_forecast" \
  | python3 -c "import json,sys,collections; \
    print(collections.Counter(f['duration'] for f in \
    json.load(sys.stdin)['attributes']['forecasts']))"
# mixed 5 and 30
```

### 2.2 No coverage gate
A window covered by a single slot still produced a confident number. There was
no signal distinguishing "priced from a full 3 hours" from "priced from 5
minutes".

### 2.3 No overlap handling
Prices were collected from any slot landing in the window with no de-duplication,
so duplicated or overlapping entries would skew the mean and could make a sparse
window appear covered.

### 2.4 Interval END treated as the slot's position
v3 tests `nem_date`, which is the interval **end**. A 30-minute slot is therefore
treated as occurring wholly at its end.

### 2.5 `hours_until_refill` can never report 0.0

`sensor.brain4_hours_until_refill`, `brain4_shadow.yaml:631`. Amber's `forecasts`
array **excludes the in-flight interval**, and the sensor compares `nem_date`
(interval end). So when the current interval is already at or below `buy_limit` —
i.e. the refill is happening *now* — it reports the time until the *next* slot's
end.

Measured live 2026-07-31: buy **$0.09** against a **$0.20** limit reported
**0.12 h**, shifting the entire 3 h pricing window ~8 minutes late.

Verify:
```bash
ssh hassio@192.168.1.9 "source /etc/profile.d/homeassistant.sh; for e in \
  sensor.brain4_hours_until_refill sensor.amber_general_price \
  input_number.brain4_buy_limit; do curl -sk -H \
  \"Authorization: Bearer \$SUPERVISOR_TOKEN\" \
  http://supervisor/core/api/states/\$e; echo; done"
```

---

## 3. Algorithm

1. Normalise each slot to true minute boundaries from `start_time`/`end_time`
   (Amber starts intervals at `:01` past; round to nearest minute). **Not**
   `nem_date`.
2. Reconstruct the in-flight interval, which the forecasts array excludes, from
   the current-price entity.
3. Refill point = **now** if the current interval is at/below `buy_limit`;
   else the earliest eligible future slot start (clamped to now); else capped.
4. Window = `[max(refill, now), refill + window_h]`, both ends capped at
   `now + horizon_cap_h`.
5. Clip every slot to the window; sort by `(start, end)`; sweep a frontier —
   each slot contributes only minutes beyond the frontier, so overlaps and
   duplicates add **zero** coverage and cannot satisfy the gate.
6. `price = Σ(minutes × price) / Σ(minutes)`.
7. `coverage_ok = covered_minutes >= window_minutes − 5`.

Window semantics, cap behaviour and the 3 h window length are **unchanged from
v3** and deliberately so — v3's own header documents that 6 h reintroduces the
non-monotonic-in-`buy_limit` bug. This change alters *how the window is priced*,
not *which window is chosen*.

---

## 4. Artifacts

| Path | Role |
|---|---|
| `/config/scripts/brain4_replacement_engine.py` | Reference implementation. Pure — no IO, no HA imports, no clock reads. |
| `/config/scripts/test_brain4_replacement_engine.py` | 139 tests (71 -> 114 -> 133 -> 139 across three review rounds), mutation-verified. Includes the 2026-07-17 13:01 `BRIDGE_SHORT` fixture and the current-price fault-parity tests. |
| `/config/scripts/brain4_scope_audit.py` | **Configuration-aware scope guard.** Inspects active YAML (comments stripped) and fails if a bridge consumer leaves the v3 horizon, if any Step 6a output reaches the bridge chain, or if a Step 6a entity is referenced outside its own packages. Fault-tested via `--config-root`. |
| `/config/scripts/brain4_replacement_shadow.py` | Python surface (recorder SELECT-only, no HA token). |
| `/config/packages/brain4_replacement_shadow.yaml` | `sensor.brain4_replacement_shadow` (+ age sensor). Inert. |
| `/config/packages/brain4_replacement_v4_shadow.yaml` | `sensor.brain4_replacement_v4_shadow` — **the Jinja port, which is what would go live**. Inert. |

Both shadow packages are isolated:
```bash
ssh hassio@192.168.1.9 "sudo grep -rn 'brain4_replacement_v4\|brain4_replacement_shadow\|brain4_replacement_engine' \
  /config/packages/*.yaml /config/automations.yaml | grep -v brain4_replacement"
# returns nothing
```

---

## 5. Test evidence

```bash
ssh hassio@192.168.1.9 "cd /config/scripts && sudo python3 test_brain4_replacement_engine.py"
# 139 passed, 0 failed
```

Test count grew 71 -> 114 (round 1: freshness, inputs, overlap conflicts)
-> 133 (round 2: current-price freshness + the 2026-07-17 13:01 `BRIDGE_SHORT`
fixture) -> 139 (round 3: current-price fault parity at the Python surface).

**The suite was mutation-verified, not merely observed to pass.** A suite that
passes first try is exactly where this project has been burned before (the
2026-07-19 circular-validation error). Each mutation was applied to the engine
and the suite re-run:

| Mutation | Failures |
|---|---|
| unweighted mean (reproduces the v3 bug) | 3 |
| remove the union frontier (double-count overlaps) | 9 |
| ignore the current interval (reproduces the live 2.5 defect) | 4 |
| remove the coverage tolerance gate | 5 |
| *restored* | **0 (all passing)** |

---

## 6. Replay evidence

1458 snapshots, 30-minute sampling, 2026-07-01 → 07-31, from the recorder
`states` table.

**`amber_forecast_archive` cannot support this replay** — it stores `slot_ts`
with no interval boundaries and therefore cannot express duration. This is the
documented Step 7 gap. Verify:
```bash
ssh hassio@192.168.1.9 'PW=$(sudo awk "/brain4_recorder_db_password/{gsub(/\"/,\"\",\$2);print \$2}" /config/secrets.yaml); \
  mariadb -h core-mariadb -u homeassistant -p"$PW" homeassistant -e "DESCRIBE amber_forecast_archive;"'
# no duration / start_time / end_time columns
```

| Result | Value |
|---|---|
| `coverage_ok` TRUE | **1458 / 1458 (100%)** |
| price delta (6a − v3) | mean **+0.0033**, median **+0.0003** |
| direction | 46.6% higher, 44.4% lower — balanced, not a one-way loosening |
| 30c sell-decision flips | 114 (7.8%) |
| `hours_until_refill` corrected | **1048 / 1458 (71.9%)**; median shift 10.2 min, **max 150 min** |
| overlapping / invalid slots | 0 / 0 |

**The 100% coverage result is what makes wiring the fail-safes safe** — they
would never have fired spuriously in 30 days. The union and coverage machinery
is insurance against degraded forecast data, not a correction of normal data.

**Largest downward corrections investigated** (to −0.4758): all are price
**spikes**, where Amber drops to 5-minute resolution and v3's unweighted mean
lets brief spike slots dominate — one produced a **$0.59** replacement price and
a ~$0.74 sell bar that would block all selling. Minute weighting correctly
dilutes a 5-minute spike to 5/180 of the window. Only 4 snapshots (0.27%) move
beyond −0.05, and none were v3's no-slot fallback path (`v3_n` = 9, not 0).

Replay script: `scripts/replay_6a.py` (repo). Deliberately **not** left on the
box, per the `scripts/ranked_window_replay.py` convention.

**Replay caveat:** `buy_limit` was held at its live 0.20 for the whole window.
If it was retuned mid-window the refill point would differ slightly.

---

## 7. Jinja port and parity

Rich's architecture decision (2026-07-31): **port to Jinja, do not keep the
`command_line` Python surface in the live path.** `expected_replacement_price`
feeds the sell gate, the replacement-risk gate and `ev_protect`. A `command_line`
producer imports the ledger's silent-death failure mode into that path — a dead
producer keeps serving its last good payload and is indistinguishable from a live
one (exactly how the ledger sat frozen 17–19 Jul while looking healthy). A
template sensor has no producer to die.

The template computes the **entire algorithm once** into a `variables:` entry
(`calc`) returning a dict; every attribute reads from that dict. Recomputing a
template this long per attribute is the duplication that caused the 2026-07-17
decision/reason mirror drift. One computation cannot drift from itself.

**Parity — both implementations rendered at the same instant, same inputs:**

| run | python engine | jinja |
|---|---|---|
| 1 | 0.1894 | 0.1894 |
| 2 | 0.1895 | 0.1895 |
| 3 | 0.1896 | 0.1896 |

Exact on every field: `coverage_ok`, `slots_used` (14), `covered_min` (180.0),
`hours_until_refill` (0.0), `refill_selector` (`current_interval`). Drift
between runs is the window sliding with `now()`, tracked identically by both.

Reproduce:
```bash
ssh hassio@192.168.1.9 'source /etc/profile.d/homeassistant.sh; \
  sudo docker exec homeassistant python3 /config/scripts/brain4_replacement_shadow.py'
# compare against sensor.brain4_replacement_v4_shadow rendered at the same moment
```

**Do not use the `parity_delta_vs_engine` attribute as the parity test.** It
compares against a sensor on a different cadence (Python: 5 min, reads the
recorder, which lags further; Jinja: 1 min, live state), so a small non-zero
delta is expected sampling noise. It is published alongside
`python_engine_age_min` and a comment saying so, precisely so it cannot become a
diagnostic that lies while someone debugs a real mismatch.

---

## 8. Pricing-only cutover contract (NOT YET APPLIED — approval withheld)

**Authoritative. Supersedes §9.** Scope: the replacement PRICE only.
`sensor.brain4_hours_until_refill` is NOT repointed (see §13).

### 8.0 ⛔ The correction that shapes this contract

An earlier draft claimed "one file changes" and "no consumer changes" because the
entity_id is preserved. **That was wrong and dangerous.** The candidate publishes
its numeric price as state **whenever a price exists, even when `coverage_ok` is
false** — verified:

```
stale forecast -> price = 0.1, coverage_ok = False, reason = forecast_stale
```

Every current consumer reads only that numeric state. Preserving the entity_id
therefore preserves nothing safety-relevant: a stale, invalid or
overlap-conflicted price would flow into the sell gate exactly as a good one
does. **The gate is only real if each consumer reads it.** This contract
therefore changes **two files and three consumer surfaces**.

### 8.1 File 1 — `brain4_economics.yaml`

**(a) Replace the producer.** Convert `sensor.brain4_expected_replacement_price`
to a trigger-based template sensor carrying the `calc` variable from
`brain4_replacement_v4_shadow.yaml`, same entity_id, exposing `coverage_ok` and
its components as attributes.

Complete trigger list — **all eight inputs**, in current HA syntax:

```yaml
triggers:
  - trigger: state
    entity_id:
      - sensor.amber_general_forecast
      - sensor.amber_general_price
      - input_number.brain4_buy_limit
      - input_number.brain4_replacement_refill_window_hours
      - input_number.brain4_replacement_horizon_hours
      - input_number.brain4_max_refill_horizon_h
      - input_number.brain4_forecast_max_age_min
      - input_number.brain4_data_max_age_min
  - trigger: time_pattern
    minutes: "/1"
  - trigger: homeassistant
    event: start
```

**(b) Gate consumer 1.** `sensor.brain4_replacement_risk_acceptable` must require
an explicitly `true` `coverage_ok` before it can approve a sale:

```jinja
{% set gate = state_attr('sensor.brain4_expected_replacement_price', 'coverage_ok') %}
{% set gate_ok = gate is boolean and gate %}
```

`gate is boolean` is deliberate: a missing attribute yields `None`, an
unavailable entity yields `None`, and a string `"False"` is truthy. Anything that
is not a real boolean `true` must take the conservative path.

### 8.2 File 2 — `brain4_shadow.yaml`, BOTH twins

Gate all four consumer paths identically in the decision template (~1170) **and**
the reason mirror (~1308):

| path | on gate closed |
|---|---|
| replacement / sell branches | cannot sell |
| `arb_buy_ok` | false |
| `ev_protect` | false |
| sell eligibility | false |

`str.replace` hits both copies — targeted edits, then re-grep:
`grep -c "set ev_protect =" == 2`, old form 0, and compare every shared gate
variable between the twins. A twin mismatch here is the 2026-07-17 lying-reason
failure repeated on a money path.

### 8.3 Exact consumer inventory (all three must be gated)

| consumer | file | currently reads |
|---|---|---|
| `sensor.brain4_replacement_risk_acceptable` | `brain4_economics.yaml` | state only |
| decision twin (`ev_protect`, sell, `arb_buy_ok`) | `brain4_shadow.yaml` ~1170 | state only |
| reason mirror | `brain4_shadow.yaml` ~1308 | state only |

### 8.4 Acceptance tests

Pure-engine tests are **not sufficient** — they cannot prove a rendered decision
is safe. Required, before and after:

```bash
python3 config/scripts/brain4_regression.py     # engine+surface, scope audit,
                                                # scope fault tests, doc audit
```

plus **rendered fault-path proofs** via `/api/template`, asserting the actual
`brain4_decision`, `brain4_reason` and `brain4_replacement_risk_acceptable`
outputs under each of: stale forecast, stale current price, unavailable helper,
temporal coverage gap, overlap conflict. Each must show **no sell, no
arbitrage buy, no ev_protect** — and both twins must agree.

Then: same-instant parity, full-July replay, live consumer search, apply-path
simulation.

### 8.5 Rollback

Back up **both** files to `.bak_pre_step6a_pricing_<YYYYMMDD_HHMM>` before
deploying. Rollback = restore both + `template.reload`. No helper or entity_id
changes, so no state migration. The pre-cutover automatic backup is the outer
boundary.

### 8.6 Deploy sequence (plan §Step 1, unchanged)

Verify Self Use → `Hold` → backup → capture critical helper values → deploy →
`check_config` → reload → **re-verify captured helpers** → settle → `Auto` →
post-Auto verification (live mode, decision event, CSV row, docker logs, twin
agreement) → session log → `sync-ha-down.sh` → path-scoped commit.

---

## 9. ⛔ SUPERSEDED — original evidence gap and option comparison (history only)

> **This section is HISTORY. Do not execute it.** The gap it describes was closed
> by the reviewer's widened replay, and its "Option A (whole-path) recommended"
> conclusion was **overturned** by the 2026-07-17 counterexample — see §13.
> Option B (pricing-only) is what §8 now specifies. Retained because it records
> why the question was asked.

**`sensor.brain4_hours_until_refill` does not only feed replacement pricing. It
feeds the bridge.**

```bash
ssh hassio@192.168.1.9 "sudo grep -rn 'brain4_hours_until_refill' \
  /config/packages/brain4_shadow.yaml | grep -v unique_id"
```

Consumers in `brain4_shadow.yaml`:
* `sensor.brain4_conservative_solar_until_refill_kwh`
* **`sensor.brain4_bridge_required_kwh`**
* **`sensor.brain4_bridge_available_kwh`**

The bridge multiplies house load by `hrs`. Correcting `hours_until_refill` to
**0.0** when the current interval is already eligible therefore drives
`bridge_required_kwh` toward zero in those moments. That is arguably *correct*
semantically — if you can refill right now you need no reserve to reach a refill
— but it is a **material change to the buy path**, and the replay says it would
trigger in **71.9% of snapshots**, with a **max window shift of 150 minutes**.

The six-step plan anticipated exactly this and required more evidence than I
produced:

> *"**Widened replay** (it feeds bridge, not just economics):
> `bridge_required`/`available`/`status`, full decisions + reasons,
> aggressive/arb/ev_protect, sell-bar trajectory."*

**My replay covered replacement price and the sell bar only. It did not cover
the bridge surface, decisions, reasons, or `aggressive`/`arb`/`ev_protect`.**
The evidence presented in §6 is therefore **sufficient for §8.1–8.2 but NOT
sufficient for changing `hours_until_refill`**.

### Two ways forward — reviewer's call

**Option A — complete the required evidence (recommended).**
Run the widened replay over the bridge surface before touching
`hours_until_refill`, then cut over 6a whole. Highest confidence, matches the
plan as written and as reviewed five times.

**Option B — scope the cutover to replacement pricing only.**
The Jinja sensor already computes its refill point **internally** and does not
read `sensor.brain4_hours_until_refill`, so deploying §8.1–8.2 alone changes
replacement pricing *and nothing else*; the bridge keeps its current behaviour
untouched.

Cost of Option B: it **breaks the reconciliation principle** stated in v3's own
header — *"BOTH now key off the same refill point"* — because the bridge would
size the floor against one refill definition while replacement prices energy at
another. v3's header argues that divergence is what made the 2026-07-17 v2
window wrong. Option B is lower risk today but knowingly introduces a
definitional inconsistency that should be closed by Option A later, not left.

**SUPERSEDED:** the whole-path option (A) is `NO-GO`. Option B, pricing-only, is
the adopted scope — see §8 and §13.

---

## 10. Known limitations

1. **Widened bridge replay — RUN, repeatedly.** No longer an evidence gap: it
   found the 2026-07-17 13:01 counterexample, which is now a known blocker with
   a permanent fixture (§13). The blocking item is the bridge recovery-horizon
   design, not missing evidence.
2. **Replay holds `buy_limit` at 0.20** — §6.
3. **Coverage gate never exercised on real data** — 1458/1458 passed, so its
   failure path is proven only by oracle tests (gaps, duplicates, truncation),
   never by production data. It is untested insurance.
4. **The Python `command_line` shadow remains deployed** alongside the Jinja
   one. It is now redundant scaffolding; retiring it after cutover would remove
   a 5-minute recorder poll and one source of confusion.
5. **Direction of travel.** 6a raises the sell bar slightly on median (+0.3c)
   and materially during spikes — the *opposite* direction from the self-fund
   idea (`sensor.brain4_self_fund_shadow`, 2026-07-30). Rich's call: address by
   tuning after implementation, not by blocking. Flagged so the reviewer does
   not read it as an oversight.

---

## 12. Response to external review (`PASS_WITH_NOTES`, 2026-07-31 14:44)

Review: `config/docs/session_logs/20260731_144435_aest__session_log__brain4_pending_improvements_review.md`
(AI-WRITE-SYNC `opal-kookaburra-river-5724`, commit `cd36851`).

### §9 evidence gap — CLOSED by the reviewer's own widened replay

The reviewer ran the widened bridge replay this design asked for: 365 samples,
post-Step-3 period. **0 bridge-status changes, 0 arbitrage-gate changes, 0
EV-protect changes, 0 sell-floor eligibility changes, 1 replacement-risk change
(`false` → `true`), 0 observed `BRIDGE_SHORT` Force Charge samples lost.**
Current interval selected as refill in 252/365 (69.0%), consistent with my
71.9% over a longer window.

Residual, carried forward: the sample is almost entirely `SURPLUS` and contains
**no natural `BRIDGE_SHORT` charging episode**, so this is not a seasonal proof.
Re-run including a `BRIDGE_SHORT` episode when one occurs.

### P1(a) — stale inputs did not fail closed → FIXED

Confirmed exactly as cited. `compute()` had no freshness parameter at all, so a
**stale but populated** forecast array covered the window perfectly and returned
`coverage_ok=true`; the Jinja also substituted plausible defaults
(`| float(0.20)` etc.) for unavailable helpers, hiding input failure in a
decision-critical path.

Fixed in both implementations:
* `coverage_ok` is now the **combined** gate — temporal coverage **and**
  `forecast_fresh` **and** `inputs_valid` **and** no overlap conflict;
* components published separately (`coverage_temporal_ok`, `forecast_fresh`,
  `inputs_valid`, `missing_knobs`, `forecast_age_s`, `max_forecast_age_s`) so a
  closed gate is always explainable from the payload alone;
* freshness uses the **source row's** timestamp against
  `input_number.brain4_forecast_max_age_min` (live 180 min), not the payload
  timestamp — which only ever proved the process ran, not that its inputs were
  current;
* **fails closed on unmeasurable age**: if a max age is demanded but the actual
  age is unknown or unparsable, the forecast is treated as stale. "I could not
  measure it" must never read as "it is fine";
* the Jinja names any unavailable helper in `missing_knobs` rather than
  silently defaulting it.

Proven live by fault injection against the deployed template:

| injected fault | result |
|---|---|
| baseline | `coverage_ok=True reason=ok` |
| forecast max age → 0 | `coverage_ok=False fresh=False reason=forecast_stale` |
| helper unavailable | `coverage_ok=False inputs_valid=False reason=inputs_invalid missing=[...]` |

Note `coverage_temporal_ok` stayed `True` under the stale-forecast fault — the
diagnostic still tells the truth about coverage while the gate closes.

### P1(b) — partial overlaps invisible, conflicting prices arbitrary → FIXED

Confirmed, and **worse than cited**. Reproduced before fixing:
* partial overlap (0–60 @ 0.10 and 30–90 @ 0.90) reported
  `slots_overlapping = 0` despite 30 real overlap minutes;
* identical intervals priced 0.10 and 0.90 returned **0.10 or 0.90 purely on
  input order**, with `coverage_ok=true` and nothing flagged.

Fixed: every overlapping minute is now measured (`overlap_min`), and an overlap
whose price disagrees with the price already covering those minutes is a
conflict (`overlap_conflicts`) that **fails the gate**. Identical duplicates stay
benign — redundant data is not contradictory data. Verdict is order-independent
(tested both orderings). Abutting intervals are correctly not overlaps.

### Test suite: 71 → 114, still mutation-verified

New coverage: stale/fresh/boundary/unmeasurable age, invalid knobs, validity
reported on early returns, duplicate-same-price, duplicate-conflicting-price,
order independence, partial overlap with and without conflict, abutting
intervals, and clean data unaffected.

Mutation results on the **new** gates (each reverts a fix; all caught):

| mutation | failures |
|---|---|
| freshness fails open on unknown age | 2 |
| drop overlap conflicts from the gate | 3 |
| count only fully-shadowed overlaps (pre-review behaviour) | 10 |
| drop `inputs_valid` from the gate | 1 |
| *restored* | **0 (114/114)** |

Python/Jinja parity re-verified after the fixes — exact on every new field
across three same-instant runs.

### P1(c) — self-fund SELL overstates the claim → ACCEPTED, caveated, redesign deferred

The review is correct: it uses **gross** export revenue and subtracts no tranche
cost, round-trip loss, friction or replacement policy, so it answers "can gross
sale revenue equal today's bill?" — not the profitability question its header
claimed. The `sellable_kwh_now` current-price basis is also not reliably
conservative, and `no_window_left` conflates three situations.

Not redesigned this session (review's own recommended order puts it last, item
8). Instead the limitation now travels **with the entity** — new attributes
`revenue_basis: gross_export_revenue_not_net_profit`, `excludes_from_revenue`,
`capacity_basis`, `not_evidence_for` — plus a blocking header. It must not be
cited as evidence that selling is worthwhile.

### P2 — documentation contract → FIXED, audit now PASSES

`brain4_documentation_audit.py` failed exactly as cited. Fixed: added curated
entries for `input_datetime.brain4_last_restart` and
`input_number.brain4_errors_today` (both introduced by
`brain4_daily_summary.yaml` in commit `2a2ae72` without an inventory update);
refreshed the generated interface appendices with `--write`; corrected
`START_HERE.md` status drift (Phase B overnight model labelled SHADOW although
promoted 2026-07-24); pushed canonical → box and re-synced so both trees match.

The audit also caught a **stale count I would not have questioned**: §3 of
CURRENT_STATE said "50 of the 61 active helpers carry `initial:`". Live truth is
**46 of 63**. Corrected, with the counting command inlined so it can be
re-derived rather than trusted.

### P0 — backups: reproduced, not yet proven

Independently confirmed and current: **one** stored backup (23 Jul, 14.1 GB) and
`sensor.backup_last_successful_automatic_backup` = **2026-02-22** — five months
of failure. The 28 Jul disk root cause is genuinely fixed (`/share` 236 GB →
558 MB; disk 21% used, ~356 GB free), but nobody had proven an automatic backup
completes since.

Triggered one to obtain the acceptance evidence; it ran (manager state
`create_backup`, working through addons). Outcome recorded in the session log.
**Cutover stays blocked until a fresh automatic backup is listed and readable.**

### Not actioned this session (owned, not forgotten)

* P1 EV reserve-recovery — Tesla Fleet authorization repair, departure contract,
  source coordination. External dependency, unrelated to 6a.
* P2 platform noise — Ecovacs re-auth, Watchman scanning backup copies (visibly
  flooding the log during this session), Shelly/Adaptive Lighting.
* Pending updates (Core 2026.7.4, Zigbee firmware, meross_lan) — all correctly
  gated behind backup proof.

## 13. Response to re-review (`FAIL` for whole-path cutover, 2026-07-31 16:20)

Re-review: `docs/brain_v4/pending-improvements-re-review-20260731.md`
(AI-WRITE-SYNC `silver-banksia-comet-6841`, commit `f74a84c`, reviewing
`fcb8661`). This response: `cobalt-wattle-meridian-4409`.

### P1 BLOCKER — refill-start semantics can cancel bridge recovery. ACCEPTED.

The full-July replay found the material episode my sampling missed. **2026-07-17
13:01 AEST:** current interval eligible at $0.11 against a $0.20 limit → refill
horizon 24 h → **0 h** → bridge required **79.5 → 1.5 kWh** → bridge status
`SHORT` → **`SURPLUS`** → a real `BRIDGE_SHORT` Force Charge recovery request
would have been **cancelled, at 50% SoC, mid-recovery**. 1 of 27 natural
`BRIDGE_SHORT` samples.

Reproduced independently before accepting. The reviewer's framing is the
correct diagnosis and is now quoted in the code:

> **"Arrival at a cheap interval is the start of replenishment, not proof that
> replenishment is complete."**

`hours_until_refill = 0` correctly answers *when cheap energy starts* — right
for a pricing window. The bridge asks a different question: *how long must the
battery carry the house, and how much reserve must be restored*. Those answers
coincided only while a refill was always in the future. Once the answer can
legitimately be 0, the bridge's horizon collapses to nothing.

**Resolution taken — Step 6a is scoped to PRICING ONLY.** The Jinja candidate
already computes its refill point internally and never reads
`sensor.brain4_hours_until_refill`, so this scoping requires no behavioural
change: the bridge keeps its v3 horizon untouched. What was missing was that the
split was implicit; it is now explicit and defended:

* a blocking scope banner in `brain4_replacement_v4_shadow.yaml` carrying the
  counterexample with its real numbers;
* a **permanent regression fixture** in the test suite asserting both that the
  refill point is 0.0 (correct for pricing) AND that using it as a bridge
  horizon collapses 79.5 kWh → 0 and flips `SHORT` → `SURPLUS`;
* a scope guard that fails if the template ever references the bridge sensor:
  ```bash
  grep -vE '^\s*#' /config/packages/brain4_replacement_v4_shadow.yaml \
    | grep -n "brain4_hours_until_refill"     # must return NOTHING
  ```

**Still owed before any whole-path cutover** (unchanged from the reviewer's
list): give the bridge its own survival/recovery horizon, or hold `SHORT`
hysteretically until the reserve gap closes; then replay all 27 recorded
recovery samples with **zero** lost `BRIDGE_SHORT` requests. That is a distinct
design task, not part of 6a, and is deliberately not attempted here.

### P1 — current-price freshness not in the gate. FIXED.

Correct: the first pass checked the current price had a numeric value, never its
age. That value both reconstructs the in-flight interval and, when at/below
`buy_limit`, decides the refill is *now* — so a stale price propagated into both
the price and the window. The live path's protection
(`sensor.brain4_data_fresh`, 15 min) is **external to Step 6a**, and a gate
depending on a guard outside itself is not a fail-closed contract.

`price_fresh` is now a term in the combined gate in both implementations, aged
against `input_number.brain4_data_max_age_min` (the same knob the live gate
uses), failing closed on unknown/unparsable age, with `price_stale` as a
distinct reason. Both new knobs were added to the Jinja trigger list so a change
to either re-evaluates the sensor.

### P1 — Python reference could mask unavailable knobs. FIXED.

Correct. `latest()` skipped `unknown`/`unavailable` rows, so the knob loop read
an older good value and left `inputs_valid = true` while a helper was
unavailable *now*. Forecasts had a source-age guard; knobs had none.

`latest()` now takes `skip_unusable`. Knob validity queries the **actual latest
row** (`skip_unusable=False`) so present unavailability cannot hide behind a
stale good value; the forecast keeps last-good + its age guard.

### P2 — Python entity dropped the new diagnostic fields. FIXED.

Correct, and a good catch: `json_attributes` is an **allowlist**, so fields
added to the script but not the YAML are silently dropped — the payload looks
complete when run by hand while the entity exposes nothing. All ten validity and
overlap fields are now listed, with a warning comment stating the coupling.
Verified live: the sensor now exposes `price_fresh`, `inputs_valid`,
`missing_knobs`, `overlap_min`, `overlap_conflicts` and the age fields.

**Exact reason preserved.** The surface rewrote every gate failure to
`insufficient_coverage`, so a stale forecast, invalid inputs or a conflicting
overlap all reported a coverage problem that did not exist — sending anyone
debugging it to the wrong place. It now passes the engine's own reason through.

### P1 — documentation drift behind a passing audit. FIXED.

The audit passed while material handoff statements were stale, because the
Step 6a design was **outside the parity set** — canonical 520 lines vs live
mirror 381, the mirror missing the entire review response. A document the audit
does not watch drifts silently; that is how the two trees diverged before.

`PARITY_FILES` now includes the Step 6a design and both review documents. Test
counts corrected (71 → 133). The reviewer's own transaction had already fixed
the widened-replay, self-fund and EV-recovery statements.

### Not attempted, and why

* **Bridge recovery horizon** — the real fix for the blocker. A separate design
  task requiring its own replay against all 27 samples; guessing at it here
  would be exactly the "fix the obvious-looking thing first" error that the
  2026-07-19 EV/load ordering constraint taught this project to avoid.
* **Self-fund net economics** — still gross revenue; caveated, redesign pending.
* **EV reserve recovery / platform noise / recorder size** — unchanged,
  externally blocked or out of scope for 6a.

## 14. Response to pricing-only re-review (`PASS_WITH_NOTES`, 2026-07-31 17:13)

Re-review: `docs/brain_v4/step6a-pricing-only-re-review-20260731.md`
(AI-WRITE-SYNC `crimson-gum-aurora-5826`, commit `ae2fabb`, reviewing `8694d2f`).
This response: `jarrah-tempest-quill-2073`.

### P1 — the "permanent scope fixture" was not configuration-aware. FIXED.

Accepted without reservation. The fixture asserted that the pure Python module
did not expose a `bridge_horizon_hours` symbol and read **zero** YAML — verified:
`grep -cE "yaml|packages/|brain4_shadow|brain4_economics"` over the test file
returns **0**. It could not fail on any of the regressions it claimed to prevent.
A guard that cannot fail on its own named regression is decoration.

Replaced with **`config/scripts/brain4_scope_audit.py`**, which inspects active
configuration (`/config/packages/*.yaml` + `automations.yaml`, comments stripped,
`.bak_`/`.pre_` excluded) and asserts three invariants:

1. no Step 6a entity is referenced outside its own packages (or the scorecard,
   an explicitly allowed shadow observer);
2. every **direct** horizon consumer still reads
   `sensor.brain4_hours_until_refill`;
3. no member of the bridge chain references any Step 6a output, and the pricing
   candidate never reads the bridge horizon.

**The guard was fault-tested, and testing it changed it twice:**

* it fired a **false positive** on `brain4_bridge_available_kwh`, which composes
  `usable_battery + conservative_solar_until_refill` and never read the horizon
  directly (verified counts: `bridge_required` 6, `conservative_solar` 1,
  `bridge_available` **0**). The invariant was wrong, not the config — corrected
  to distinguish direct consumers from the wider chain;
* the first fault-injection run "passed" every injection because the config root
  was hardcoded to `/config`, so the harness audited the real tree. A
  `--config-root` override was added; **an untested guard is indistinguishable
  from a decorative one, which is the defect being fixed.**

Re-run against mutated copies, it now fails correctly on: bridge horizon
repointed; bridge consumer reading a Step 6a entity; pricing candidate reading
the bridge horizon; unrelated package referencing a Step 6a entity. Passes clean
against live config.

### P1 — cutover contract incomplete and contradictory. FIXED.

Correct on both counts. §8 is rewritten as **one authoritative pricing-only
cutover contract** with the complete **eight-input** trigger list (both
freshness helpers were missing, though the deployed shadow already triggers on
them), the exact consumer diff (no consumer changes — entity_id is preserved),
fail-safe wiring for both twins, acceptance tests, and rollback.

§9 — the original evidence gap and its "Option A whole-path recommended"
conclusion — is now explicitly marked **SUPERSEDED, do not execute**, with a
pointer to §8 and §13. It is kept because it records why the question was asked.

### P2 — Python reference masked current-price unavailability. FIXED.

Correct. The surface called `latest(cur, PRICE_ENTITY)` with the last-good
default, so it could serve a usable price while the entity was `unavailable`
right now and publish `price_fresh`/`inputs_valid`/`coverage_ok` true — while the
Jinja candidate fails closed immediately via `has_value()`. The reference would
have disagreed with the candidate in exactly the failure it exists to model.

Now uses `skip_unusable=False` for the current price (the forecast keeps
last-good plus its age guard). Added surface-level tests with a stub cursor
covering: last-good vs actual-latest divergence when unavailable, agreement when
healthy, and the no-rows case. Mutation-verified — forcing `skip_unusable=True`
fails 3 tests. Tests 133 → **139**.

### Unchanged and still owed

Whole-path Step 6a stays `NO-GO`. The bridge still needs its own
survival/recovery horizon, replayed against all 27 recorded `BRIDGE_SHORT`
samples with zero lost requests. Not attempted here.

## 11. References

* Six-step plan: `~/.claude/plans/logical-giggling-music.md`
* Session logs (remote canonical `/config/docs/session_logs/`):
  * `20260731_134515_aest__session_log__step6a_replacement_shadow.md`
  * `20260731_141953_aest__session_log__step6a_jinja_port.md`
* `docs/brain_v4/CURRENT_STATE.md` §8.7
* v3 design rationale: `brain4_economics.yaml:700-760` (read before changing the
  window length — the 3 h choice is load-bearing and non-obvious)
