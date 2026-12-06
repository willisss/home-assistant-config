# Brain4 paired-carry pure engine and replay implementation

**Status:** OFFLINE ENGINE REVIEW REPAIRS COMPLETE; 168 ASSERTIONS PASS; REPLAY
DESCRIPTIVE ONLY; NOT DEPLOYED; SHORT RE-REVIEW REQUIRED
**Date:** 2026-08-06
**AI-WRITE-SYNC:** `lilac-wombat-protractor-8273`
**Approved design:** `paired-carry-shadow-design-20260805.md`, v5 closeout
`PASS` at `d6a74fa`
**Pre-build screen:** `paired-carry-grid-attributed-volume-screen-20260806.md`
at `dff9638`
**Independent review:** `paired-carry-engine-implementation-review-20260807.md`,
`PASS_WITH_NOTES` with 0 P0 / 2 P1 / 6 P2
**Review repairs:** `paired-carry-engine-review-fixes-20260807.md`, marker
`saffron-otter-compass-2841`

## Outcome

The separately authorised pure-engine build is complete. One standard-library-
only module evaluates both reviewed views from one immutable snapshot:

1. `sale_funds_purchase` — minimum sale whose revenue recovers the measured
   acquisition cost plus the full-campaign friction allowance; and
2. `profit_carry` — minimum sale that additionally earns the configured spread
   on every exported kWh.

The module has no I/O and no token, Home Assistant entity, package, state file,
service call, decision consumer or actuator path. It was not copied to
`/config/scripts/` on the live host. The replay was run from two ephemeral files
under the Core container's `/tmp`; both were removed after execution.

This is still Brain4. It consumes the accepted Brain4 accounting, efficiency,
friction, reserve, ledger and bridge contracts. It is not a Brain5 controller
and does not replace the live decision engine.

## Repository surfaces

- `config/scripts/brain4_carry_engine.py` — pure calculation engine, no I/O;
- `config/scripts/test_brain4_carry_engine.py` — dependency-free oracle suite;
- `scripts/brain4_carry_replay.py` — SELECT-only historical evidence harness;
  JSON to stdout only; and
- this report plus its exact `config/docs/brain_v4/` mirror.

No package, helper, automation, command-line sensor, dashboard card or state
file was created. Merely placing the engine under the repository's canonical
script tree does not deploy it to Home Assistant; the normal sync/deploy path
was deliberately not used.

## Pure-engine result

All 28 required fixture groups from design §12 pass: **168 assertions, 0
failures**.

The suite covers:

- the fixed 4 kWh canonical example for both policy views;
- exact equivalence with the incumbent observed-cost break-even/profit bars;
- negative, singular and variant-specific sell-price filtering before division;
- mixed 5/30-minute intervals, `:00:01` normalization, clipping and partial
  final intervals;
- AC-import, AC-export and stored-domain separation with executable rejection
  of cross-domain comparisons;
- raw `grid_share` attribution, 3.950/4.000 kWh shortfall/overdelivery booking,
  the hard total-gain anchor, eight-quantum signal and dynamic bias tolerance;
- the trailing-gap P90 anchor deadline and 240-minute ceiling;
- exact P90/load-profile battery-bound solar reservation, pass and block cases,
  monotonicity, multi-site handling, gap/conflict/stale failure and lower-load
  sensitivity;
- empirical P10 charge taper and unknown-bin blocking;
- stored reserve, ledger reconciliation, legacy bridge observation and the hard
  redesigned-bridge dependency;
- immutable Brisbane buy-day budget clipping across a real midnight, with no
  reset, plus hold, refractory, rank hysteresis, exit-price margin and immediate
  safety exit;
- restart/corrupt-state/expiry/operator-clear behavior;
- duplicate/overlapping interval protection and lossless terminal funnels;
- scenario-specific central/P10/P90 schedules propagated through exogenous
  load/PV rows proven equal by value, with the profit range derived from
  accepted physical energy and `profit_confidence_interval_aud: null`; and
- float/microsecond timestamp parsing, UTC-naive archive conversion, non-empty
  assertions and parser-error failure.

Two defects were caught by the fixtures during implementation:

1. a prospective 3.999 kWh physical cap initially borrowed `ENERGY_TOL` and
   incorrectly planned 4.000 kWh; planning is now strict; and
2. equal-price partially overlapping sell rows initially could expose the same
   physical minutes twice; any partial overlap now fails closed.

The prospective $1.00 exposure ceiling is also strict. It cannot borrow
`CASH_TOL`; that tolerance remains limited to measured/reconciled cash
identities as designed.

### Canonical economics

For 4 kWh bought at 5 c/kWh, RTE 0.88, friction 3 c/kWh and a 15 c/kWh sale:

| View | Sell | Retain | Modelled profit |
|---|---:|---:|---:|
| Sale-funded purchase | 2.0373 kWh | 1.4827 kWh | $0.0000 |
| Profit carry, 3 c spread | 2.5467 kWh | 0.9733 kWh | $0.0764 |

Retained energy remains unpriced: `retained_value_aud: null` and
`retained_value_booked: false`.

## Historical replay result

The harness was run inside Home Assistant Core against the frozen reviewed buy
cutoff `2026-08-06 04:56:47 UTC`, with the Step-3 profile explicitly frozen at
`2026-08-06 18:39:59 AEST`. Database access was guarded to `SELECT`/`WITH` only.

### Source integrity

- Amber buy snapshots: 925/925 parsed; 0 timestamp errors;
- Amber sell snapshots: 925/925 parsed; 0 timestamp errors;
- raw grid: 55,035 timestamp rows parsed; 0 parser errors; 34 explicit invalid
  states retained as invalid;
- raw charge: 13,062 parsed; 0 parser errors; 34 explicit invalid states;
- raw SoC: 1,346 parsed; 0 parser errors; 36 explicit invalid states;
- recorded physical-headroom attribute: 70,963 parsed; 0 parser errors; 57
  explicit invalid states;
- solar archive: 15,744 rows parsed; 0 errors; 149 snapshots over 14.91 days;
- Step-3 load profile: `ev_subtracted=true`, `ratio_ok=true`, 24 hours,
  `hours_capped=false`, `samples_min=7`, no error; and
- every required series was non-empty. Invalid states were retained and block a
  window if they intersect it; none was coerced to zero.

Recorder queries deliberately include a one-day boundary buffer so
last-observation-carried-forward integration can establish the state at the
first/last window boundary. The row counts above are therefore larger than the
unbuffered counts in the pre-build screen and must not be compared as if they
were the same query.

### Lossless observed-eligibility funnel

This branch uses later realized prices and is explicitly a perfect-foresight
upper bound, not expected or achievable P&L.

| Stage | Events | Days | Clusters |
|---|---:|---:|---:|
| Buy source snapshots | 925 | — | — |
| Cheap source snapshots | 648 | — | — |
| De-duplicated cheap opportunity events | 641 | — | — |
| Observed-cost price candidates | 100 | 10 | 2 |
| Executable solar-gate survivors | 44 | 5 | 2 |
| Entire 24.24-minute buy leg remains cheap | 43 | 5 | 2 |
| Grid-attributed charge ≥3.950 kWh | 2 | 1 | 1 |

The terminal funnel reconciles exactly: 641 candidates, 641 terminal outcomes,
zero missing, duplicate or extra IDs. Terminal reasons are 542 price, 54 solar
headroom, 2 solar input, 41 charge volume and 2 pending confirmation.

The decisive 43-event measurement population reproduces the pre-build screen:

| Quantity | Min | P25 | Median | P75 | Max |
|---|---:|---:|---:|---:|---:|
| Total charge | 0.0000 | 0.0597 | 0.3338 | 0.8553 | 4.3993 kWh |
| Grid-attributed | 0.0000 | 0.0018 | 0.0042 | 0.0057 | 4.3993 kWh |

Both ≥3.950 kWh events remain the adjacent 29 July Force Charge windows at
12:26:59 and 12:56:59 AEST. They are one opportunity date, not two independent
campaign confirmations.

The executable solar stage reports 44 survivors. The independent review
resolved the earlier ad-hoc count of 46: its two extra candidates used solar
snapshots aged 485.0 and 605.1 minutes against the required 180-minute freshness
gate, which the ad-hoc screen omitted. **44 is correct.** The replay now
publishes the gate and its oldest-contributing-row basis; no threshold was
changed and 46 is not a target.

This observed funnel is explicitly an upper bound rather than the full §13.3
campaign funnel. It does not apply taper, cash, sell-budget, anchor-
reconciliation or anchor-timeout attrition, and its flat 9.9 kW buy leg is a
screening proxy. The synthesized 30-minute sell duration and the future-fitted
Step-3 load profile are declared in output and prohibited from causal evidence.

### Two policy views on the observed successes

Each event bought 4.000 kWh at 3 c/kWh and selected the later 20 c/kWh realized
sell interval. Per event:

| View | Acquisition | Friction | Sell | Retain | Modelled profit |
|---|---:|---:|---:|---:|---:|
| Sale-funded purchase | $0.1200 | $0.1056 | 1.1280 kWh | 2.3920 kWh | $0.0000 |
| Profit carry | $0.1200 | $0.1056 | 1.3271 kWh | 2.1929 kWh | $0.0398 |

The two-row aggregate is intentionally labelled descriptive perfect foresight.
It must not be reported as expected return, and the one-campaign-per-day rule
means it must not be represented as two simultaneously realizable campaigns.

## Causal replay gate: insufficient model evidence

The as-known-at-the-time physical branch correctly failed closed. It publishes
no causal profit, no robustness range and no profit confidence interval. Three
active independent gaps remain:

1. the frozen Amber retained window is 19.08 days, below the required 30;
2. the solar archive covers 14.91 days, below 30;
3. a causal P10 taper table needs 30 pre-decision days for each replay cursor.

Two former gaps are resolved in the current harness: it reads exact sell
interval boundaries from Recorder attributes rather than synthesising
30-minute rows, and it builds the Step-3 load profile separately from the seven
days strictly before each candidate tick. Those repairs do not open the causal
gate; the three active reasons above still keep every causal profit and
robustness output null.

The first two improve with time. The third is structural: with a rolling
30-day Recorder window, the required 30 pre-decision taper days leave no later
causal replay window. It needs longer retention, a permanent taper-input
archive, or a separately reviewed change to that evidence requirement.

Consequently:

- the reviewed P1 repairs and replay labels are ready for a short independent
  re-review;
- the observed screen is descriptive and retains two-cluster coverage;
- the required 30-day causal replay evidence gate is **not passed**;
- no isolated Home Assistant package should be deployed yet; and
- the bridge redesign remains a hard prerequisite for any sell-path
  `would_sell` evidence regardless of replay maturity.

## Isolation proof

- `brain4_carry_engine.py` contains no file, network, subprocess, database or
  Home Assistant import;
- the replay rejects non-SELECT SQL and writes JSON only to stdout;
- both outputs hard-code `shadow_only: true`, `feeds_decision: false`, and
  `actuation_path: none`;
- no package or automation references `brain4_carry_engine`;
- no state file or entity exists; and
- the two exact `/tmp/brain4_carry_*_lilac.py` execution files were removed.

## Required repair re-review

Run a short independent re-review before any package/deployment work. At
minimum, verify scenario schedules reach the propagator, the published range is
derived from accepted physical outcomes, exogenous equality is value-based,
the Brisbane buy-day survives midnight, all anti-churn constants are exercised,
the one-population funnel cannot misclassify a later stage, and each retained
upper-bound/causal limitation is present in replay output.

Suggested review prompt:

```text
Perform a bounded adversarial re-review of the Brain4 paired-carry review fixes:

- config/scripts/brain4_carry_engine.py
- config/scripts/test_brain4_carry_engine.py
- scripts/brain4_carry_replay.py
- docs/brain_v4/paired-carry-engine-review-fixes-20260807.md

Treat paired-carry-shadow-design-20260805.md and the 7 August review as the
contract. Re-run all 28 fixture groups. Attack P1-1 with divergent schedules,
capacity/floor clamps and deliberately false planner profits; attack P1-2 at
Brisbane midnight and every hold/refractory/rank/price boundary. Verify the
frozen replay remains 925/648/641/100/44/43/2, later populations are strict
subsets of the one de-duplicated population, parameters/assumptions are
published, and all five causal reasons keep profit and robustness null. Confirm
that no package, entity, state file, service call, decision consumer or actuator
path exists.

Return PASS, PASS_WITH_NOTES or FAIL for the implementation only. Rank findings
P0/P1/P2 and state exact bounded fixes. Do not deploy a package, publish the
scripts to the live box, create entities or modify controller behavior.
```
