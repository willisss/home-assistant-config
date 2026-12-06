# Brain4 paired-carry implementation review fixes

**Status:** OFFLINE REVIEW REPAIRS COMPLETE; 168 ASSERTIONS PASS; FROZEN
REPLAY REGRESSION PASS; NOT DEPLOYED; SHORT RE-REVIEW REQUIRED
**Date:** 2026-08-07
**AI-WRITE-SYNC:** `saffron-otter-compass-2841`
**Repairing:** independent review `paired-carry-engine-implementation-review-20260807.md`
of commit `67e98b7`, verdict `PASS_WITH_NOTES` with 0 P0 / 2 P1 / 6 P2

## Outcome

Both P1 findings are implemented and covered by tests that discriminate the
properties the original fixtures only named. Three P2s are closed in code and
three are retained as explicit, machine-readable limits of the observed replay.
The engine remains a pure Brain4 calculation module. No Home Assistant package,
helper, entity, state file, automation, service call, decision consumer or
actuator path was created or deployed.

The frozen observed replay still produces exactly:

```text
925 buy snapshots
648 cheap source snapshots
641 de-duplicated opportunity events
100 observed-price candidates
44 solar-screen survivors
43 fully-cheap measurement windows
2 windows with direct grid attribution >= 3.950 kWh
```

The 641-candidate terminal funnel remains lossless. The causal branch remains
`insufficient_model_evidence`; this patch does not open or weaken that gate.

## P1-1 — closed: scenario schedules now drive physical propagation

`decision_robustness()` now requires every central/P10/P90 plan to contain an
explicit sparse schedule. `merge_campaign_schedule()` clears any decision
fields from the recorded physical input, makes a private copy per scenario and
merges charge/export power by validated interval index. Missing, duplicate,
out-of-range or simultaneously charging/exporting schedule rows fail closed.

`propagate_physical()` now reports accepted campaign charge/export energy after
self-use, headroom, protected-floor and power-cap constraints. It derives
acquisition cost, revenue, the full-campaign friction allowance and
`realized_counterfactual_profit_aud` from accepted physical energy. The
robustness range is the min/max of those propagated outcomes; planner-supplied
`modelled_profit_aud` is not used.

The former object-identity assertion is gone. Exogenous equality is checked by
the values of every scenario's `(duration_h, load_kw, pv_kw)` rows. Fixture 27
deliberately supplies bogus planner profits and three different schedules. It
now proves:

| Scenario | Final stored | Propagated profit |
|---|---:|---:|
| central | 20.829545455 kWh | $0.0472 |
| P10 residual | 20.397727273 kWh | $0.0236 |
| P90 residual | 19.965909091 kWh | $0.0000 |

All three traces retain byte-equivalent exogenous columns, while all three
stored outcomes differ. A scenario without a schedule returns
`insufficient_model_evidence`.

## P1-2 — closed: immutable buy-day budget and complete anti-churn controls

`campaign_budget()` now requires the buy-start timestamp and a mapping of
ordinary ranked sell minutes by local day. It derives and publishes
`campaign_budget_day` from the buy start in `Australia/Brisbane`, consumes only
ordinary minutes from that frozen day, carries cumulative campaign minutes
across midnight and explicitly publishes `local_midnight_reset_applied: false`.

`clip_schedule_to_budget()` requires that pinned budget object, preserves the
day and all minute components, clips the final interval exactly and reports
terminal `budget_exhausted` only when the objective schedule extends beyond the
remaining budget.

`campaign_schedule_control()` implements all four inherited ranked-engine
controls:

- 20-minute confirmed-schedule hold;
- 20-minute post-exit re-entry refractory;
- 30-minute rank-movement hysteresis; and
- the 2 c/kWh wider active-sale exit margin.

Safety and price-margin exits remain immediate inside the hold. Fixture 18 now
starts a campaign at 23:50 AEST on 6 August, applies next-day ordinary minutes,
and proves that the campaign remains pinned to 6 August with only five minutes
left. Its ten-minute post-midnight interval clips at 00:05, reaches zero and
ends `budget_exhausted`; the next day grants no reset. The fixture also tests
both boundaries of every anti-churn control. Active-state restoration requires
the original buy date and exact budget identity, so restart cannot regrant the
day's minutes.

## P2 dispositions

### Closed in code

- **P2-6, funnel population:** the replay now de-duplicates the cheap
  opportunity population once and derives the price stage as a strict subset of
  those retained IDs. A synthetic fixture reproduces the former latent
  population hazard and proves it cannot occur.
- **P2-7, fail-open acquisition label:** `no_later_sell_candidate` and
  `uneconomic` now publish `would_buy: false`; regression assertions cover both.
- **P2-8, reproducibility/dead input:** capacity, lot, buy limit, RTE, friction,
  spread, charge/discharge caps, flat-proxy duration, forecast freshness and
  minimum replay days are CLI inputs and are published in output. The unused,
  wrongly named `sensor.brain4_fast_soc_pct` Recorder read and failure gate were
  removed.

### Observed-screen limits and subsequent replay repairs

- **P2-3, incomplete attrition:** the observed result is now labelled a
  `pre-build observed upper-bound screen; not the full executable campaign
  funnel`. Output enumerates implemented reasons and separately lists taper,
  cash, sell-budget, anchor-reconciliation and anchor-timeout as not evaluated.
  It also declares the flat configured charge-cap buy leg and absence of
  starting-SoC taper. Counts downstream of these omissions are upper bounds.
- **P2-4, synthesized sell duration:** the observed branch now reads exact
  `start_time`/`end_time`/`duration` boundaries from Recorder attributes; it
  does not synthesise 30-minute sell rows. The permanent archive still lacks
  those boundaries, so they remain durability work rather than a causal gate
  opener.
- **P2-5, future Step-3 profile:** every solar gate now builds its own
  trailing-seven-day profile strictly before that candidate tick. The
  observed-price branch remains explicitly an upper-bound screen; no
  post-decision load profile is used in the solar gate.

P2-3 remains an observed-screen limit and is not silently promoted to completed
causal machinery. P2-4 and P2-5 are repaired in the replay, but they do not
make the observed branch causal. Implementing the full §13.3 funnel remains
later package/replay work after the causal data contracts exist.

## 44-versus-46 resolution

The independent reproduction established that the executable count of 44 is
correct. The two extra ad-hoc candidates used solar snapshots aged 485.0 and
605.1 minutes, over the required 180-minute freshness limit. The earlier screen
had no freshness gate. Replay output now publishes the maximum age, the
oldest-contributing-row basis, and this resolution. There is no threshold change
and 46 is no longer treated as a target.

## Validation

- `python3 config/scripts/test_brain4_carry_engine.py`: **168 passed, 0 failed**
  across the original 28 fixture groups.
- `python3 -m py_compile` on engine, fixtures and replay: pass.
- Frozen SELECT-only replay at cutoff `2026-08-06 04:56:47 UTC`, Step-3 cursor
  `2026-08-06 18:39:59 AEST`: **925/648/641/100/44/43/2**, lossless funnel.
- Causal output: `insufficient_model_evidence` with three active reasons and
  two explicitly resolved gaps; causal profit, robustness range and profit
  confidence interval remain null.
- Temporary replay files removed and verified absent.
- No active package or automation references the engine or replay.

## Remaining gates

1. Short independent re-review of this repair commit.
2. The bridge redesign remains a hard dependency for any sell path.
3. The 30-day as-known causal evidence contracts remain unavailable.
4. A shadow-only package still requires a later explicit approval.

This is not Brain5 and is not deployment authorization.
