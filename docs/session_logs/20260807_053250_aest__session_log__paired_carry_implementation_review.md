# Session Log — Paired-carry engine and replay: independent implementation review

**AI-WRITE-SYNC:** `basalt-heron-quadrant-5169`

**Timestamp (AEST):** 2026-08-07 05:32:50
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`), read-only
**Previous marker observed:** `lilac-wombat-protractor-8273` from commit `67e98b7` trailer and `/config/docs/session_logs/20260806_233001_aest__session_log__paired_carry_engine_and_replay.md`

## Scope

Independent adversarial implementation review of commit `67e98b7` against the
approved v5 design contract and its closeout `PASS`. Review and documentation
only. No package, helper, script, entity, automation, decision path or actuator
change; no shadow implemented or deployed. All Recorder and archive access
`SELECT`-only. Only this session log and the review report were published to the
live host's documentation tree when the transaction was closed.

## Verdict

**PASS_WITH_NOTES** — 0 P0, 2 P1, 6 P2.

## Findings

- **P1-1** `decision_robustness` discards each scenario's re-planned schedule and
  propagates identical physics for all three, so
  `decision_robustness_profit_range_aud` is a decision-model spread published
  under a causal name. `physical_inputs_shared` is a tautology. Fixture 27 is
  false-green — its planners carry no schedule at all. Latent today because the
  causal branch fails closed unconditionally.
- **P1-2** §9's `campaign_budget_day` Brisbane pin is absent, and
  `REENTRY_REFRACTORY_MIN` / `HYSTERESIS_MIN` / `EXIT_PRICE_MARGIN` are declared
  and never used. The implementation report claims fixture coverage for "no
  midnight reset"; fixture 18 contains no date.
- **P2-3** replay implements 5 of 11 §13.3 attrition reasons; taper, cash,
  sell-budget and anchor stages are structurally unreachable, so "44 → 43 → 2"
  is an upper bound. Buy leg fixed at flat 9.9 kW contrary to §7.2.
- **P2-4** observed branch synthesizes 30-minute sell rows, which the causal
  branch explicitly refuses to do. Non-binding on the reported events.
- **P2-5** Step-3 load profile is future data for every candidate and is not
  among the four declared causal gaps.
- **P2-6** two independent de-duplications can misassign funnel stages; verified
  **not** to bite on current data (0 missing, 0 misclassified).
- **P2-7** `would_buy: true` on `no_later_sell_candidate` and `uneconomic`.
- **P2-8** replay economic constants hardcoded and unpublished;
  `sensor.brain4_fast_soc_pct` fetched and gated on but never used.

## Open item resolved

The implementation's self-declared 44-versus-46 solar-stage discrepancy is
explained. The two extra rejections are `solar_snapshot_stale` at 485.0 and
605.1 minutes against the 180-minute `brain4_forecast_max_age_min` (live value
confirmed 180) — both late-evening 5 August candidates. The ad-hoc screen
applied no freshness gate; §7.1 requires one. **44 is correct; 46 was missing a
required gate.** Nothing should be tuned.

## Independent reproduction

Re-derived from live data rather than accepted on assertion: 925/925 archive
snapshots; 648 → 641 → 100 funnel head; both 29 July volume successes at
4.3992 / 4.3993 kWh grid-attributed with 0 source gaps and 0 minutes above 20 c;
booked `B` 4.0000 / `C` $0.1200 with exact overdelivery proration; both policy
views at 1.1280 / 2.3920 / $0.0000 and 1.3271 / 2.1929 / $0.0398; canonical
§2.5 fixture; all eight live helper values; UTC-naive archive semantics; and
full isolation on the live host (no files, no entities, no `/tmp` leftovers, no
package or automation reference). Fixture suite re-run: 123 assertions, 0
failures.

## Files touched

- `docs/brain_v4/paired-carry-engine-implementation-review-20260807.md` (new)
- `config/docs/brain_v4/paired-carry-engine-implementation-review-20260807.md` (new mirror, md5-identical)
- this session log

Live documentation-only publication:

- `/config/docs/brain_v4/paired-carry-engine-implementation-review-20260807.md`
- `/config/docs/session_logs/20260807_053250_aest__session_log__paired_carry_implementation_review.md`

## Actions and validation

- Inspected commit `67e98b7` path-by-path before writing; it contains no YAML,
  package, automation, protocol or checklist change.
- Re-ran all 28 fixtures: 123 assertions passed, 0 failed.
- Reproduced the archive, attribution, booking and economic figures described
  above with `SELECT`/CTE-only data access.
- Confirmed the canonical review and `config/docs/` mirror are byte-identical.
- Confirmed the live controller remained isolated from paired carry: no engine,
  shadow package, entity, state file or temporary replay file exists there.
- Published only the review report and this immutable log to the live
  documentation tree; publication completed at 2026-08-07 09:13:58 AEST.

## Outcome

**PASS_WITH_NOTES.** The observed accounting and replay results stand. The two
P1 findings must close before the causal evidence gate can open; this review is
not authorization to build or deploy a Home Assistant package.

## Next actions

1. Repair scenario-specific schedule propagation and replace fixture 27 with a
   discriminating physical-outcome test.
2. Pin campaign budget to the Brisbane buy date and add a real midnight test;
   implement or explicitly defer the unused anti-churn controls.
3. Correct the implementation report's evidence labels and resolve or accept
   the six P2 notes before another implementation review.
