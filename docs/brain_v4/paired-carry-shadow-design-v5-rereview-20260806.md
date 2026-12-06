# Independent closeout re-review — paired-carry shadows design v5

**Reviewing:** `docs/brain_v4/paired-carry-shadow-design-20260805.md` as revised under `cobalt-quokka-almanac-4726` (commit `2d107b7`)
**Immutable predecessor reviews:**
- `paired-carry-shadow-design-review-20260805.md` (`ada701e`) — v1 `FAIL`, 3 P0 / 7 P1 / 6 P2
- `paired-carry-shadow-design-rereview-20260806.md` (`a6dbfa1`) — v2 `FAIL`, 2 P0 / 4 P1 / 5 P2
- `paired-carry-shadow-design-v3-rereview-20260806.md` (`08adc2d`) — v3 `FAIL`, 1 P0 / 3 P1 / 3 P2
- `paired-carry-shadow-design-v4-rereview-20260806.md` (`f3e9c82`) — v4 `PASS_WITH_NOTES`, 0 P0 / 1 P1 / 3 P2

**Re-review date:** 2026-08-06
**AI-WRITE-SYNC:** `viridian-tapir-lodestar-9174`
**Predecessor marker observed:** `cobalt-quokka-almanac-4726` (commit `2d107b7` trailer and its session log)

## Verdict

**PASS** — for the design contract.

All four v4 findings are closed. No P0 or P1 remains. Two P2 clarifications are
recorded below; neither blocks, and neither changes any outcome on current data.

Under the document's own rule that implementation waits on P0/P1 resolution, the
design contract is now approved. **That is not authorization to build.** The
design itself defers three further preconditions, all correctly stated and all
still outstanding: the pre-build direct grid-attributed volume screen (§13.3),
the bridge redesign as a hard dependency for anything on the sell path (§8.1),
and Rich's explicit approval.

Findings: **0 × P0, 0 × P1, 2 × P2.** Residual v4 findings: **none.**

---

## Verification of §16.4 (v4 findings)

| v4 finding | Verified |
|---|---|
| **P1-1** soak gate unreachable at the observed confirmation rate | **Closed, on all four counts.** §13.3 makes replay authoritative for opportunity frequency and cluster distribution and requires the direct grid-attributed screen with source-row count, non-empty assertion, parser-error count and distribution. §14 reduces phase A to two distinct-date measurement-integrity confirmations, makes the plan→confirm funnel and the `grid_attributed_buy_kwh` distribution its primary output, and records the five-to-seven-week equivalent of the retired gate so it "cannot be mistaken for a 14- or 20-day soak". |
| **P2-2** five-minute margin not evidence-derived | **Closed.** §4 derives it from the measured ~2.3 c/kWh mid-horizon residual (2.55 → 3.15 kWh, ≈3.7 min at 9.9 kW, rounded up), and labels it explicitly as approximately one-sigma policy rather than a tail guarantee, with replayed coverage and tail misses required. |
| **P2-3** solar gate re-evaluation unstated | **Closed, better than asked.** §7.1 declares it a pre-buy gate evaluated once and retained as the acquisition justification, explicitly not a post-buy veto, and requires publication of the original planned sale start, the actual selected start, the window-length drift **and a replayed adjusted-headroom counterfactual at the later start** — which makes the drift measurable rather than merely disclosed. |
| **P2-4** P90/P50 pairing unjustified; headline unqualified | **Closed.** §7.1 states the pairing is deliberate policy and not uniformly conservative, gives the reason (the median is the only calibrated, gated Step-3 profile; a thin-sample lower quantile would be invented), requires a pre-decision-residual lower-load sensitivity, and forbids any tail-confidence claim. §1 now leads with the joint 49-of-100 / 8-day / 2-cluster result. Fixture 16 adds the correct monotonic assertion that a lower-load sensitivity must reserve at least as much solar as P50. |

### Three things this revision did that were not asked for

- **It refused the easy fix.** §14: "If the retained window has no directly
  confirmable 4 kWh events, surface that fact for a separate position-size
  decision; **do not weaken the lot or anchor contract inside implementation**."
  The measurement contract is the expensive part of this design, and relaxing it
  to make the evidence easier would have been the natural shortcut.
- **It refused to launder the upper bound.** §13.3 requires the direct
  grid-attributed and total-charge distributions to stay separately labelled,
  states that total `sensor.fox_battery_charge` "must never be labelled
  confirmable", and records that the v4 baseline of 3-of-8 days "is a reason to
  measure the gap, not evidence that the fixed lot already fits natural
  charging". That is the correct reading of a caveat I attached to my own number.
- **It turned my own screening defect into a contract requirement.** The v4
  review disclosed that its first joint screen returned a spurious zero because a
  bare `except` discarded every SoC row parsed from a microsecond timestamp. §13.3
  now fails an empty or partially discarded measurement series as
  `insufficient_measurement_evidence`, "never a plausible zero", and fixture 28
  requires float/microsecond timestamps to parse without silent row loss and stage
  totals to reconcile to the de-duplicated candidate count. Converting a
  reviewer's method error into a testable invariant is the right instinct.

---

## P2 findings

- **P2-1 — §13.3's two-cluster gate does not name the funnel stage it is measured
  at.** The gate ("an aggregate from a window with fewer than two clusters is
  descriptive only and cannot pass the evidence gate") now sits alongside a funnel
  with several stages — price candidate, solar-gate survivor, fixed-lot plan,
  confirmed. The cluster count differs by stage, so the stage must be named.
  **I checked, and it passes either way on the retained window:** solar-gate
  survivors give 8 days across 2 clusters (25–30 Jul, 4–5 Aug); the three days
  that also clear 3.950 kWh of cheap-window charge are 25 Jul and 28–29 Jul,
  which under the 48-hour rule are *also* 2 clusters. So this changes nothing
  today — but a future window could pass on the permissive stage and fail on the
  binding one. Name the stage (the confirmable stage is the conservative choice)
  and report the cluster count at each.
- **P2-2 — Two outcome namespaces are maintained correctly but never declared.**
  §10's table is introduced as exhaustive for the *sensor* ("Each sensor state is
  one of"), while `insufficient_model_evidence` (§13.2) and
  `insufficient_measurement_evidence` (§13.3, fixture 28) are *replay-harness*
  outcomes and are correctly absent from it. The separation is consistent
  throughout — but it is never stated, and an implementer reading §10 as the
  complete token list would plausibly add both as sensor states. One sentence
  distinguishing sensor states from replay outcomes prevents that.

---

## Closing assessment

Across five rounds the architecture has not moved since v2, and each round's
defect was strictly downstream of the previous fix:

| Round | Blocking defect | Layer |
|---|---|---|
| v1 | singular formula; degenerate maximizer; unsound bridge substitution | arithmetic and contract |
| v2 | lot below the instruments' noise floor; solar knob reversed | measurement |
| v3 | gross-PV reservation blocked the primary campaign shape | physical model |
| v4 | soak gate unreachable at the observed confirmation rate | evidence plan |
| v5 | — | — |

That is convergence, and the sequence is worth keeping: every defect was found by
checking a claim against live data rather than by reading the prose. The design
is now specific enough that its claims are checkable, which is the property that
made the last three rounds productive.

What remains genuinely uncertain is not the contract but the world: whether
natural charging on this site delivers 4 kWh of *grid-attributed* import inside
qualifying cheap windows often enough to confirm campaigns at a useful rate. The
design now says so plainly and puts that measurement before the build rather than
after it. That is the correct place for it.

---

## Validation performed by this review

- Commit `2d107b7` inspected before any write: no `*PROTOCOL*` or `*CHECKLIST*`
  file touched and no path outside `docs/` and `config/docs/`, confirming the
  documentation-only claim by path.
- Predecessor marker `cobalt-quokka-almanac-4726` observed and reported; new
  marker `viridian-tapir-lodestar-9174` verified absent from the worktree and all
  commit history before the first write. §17's `-v5-rereview-` filename honoured;
  all four predecessor reviews verified present and unmodified.
- **Mirror and live parity independently verified**, not accepted on assertion:
  canonical, `config/` mirror and the live host copy of the design all hash to
  `55cf91972199ecfd30aca01acc618c26f8be25308bae005ec8b205e2c9f93900`.
- Cluster arithmetic for P2-1 recomputed from the v4 screen results under §13.3's
  48-hour rule at both the solar-survivor and charge-qualified stages.
- Outcome-token consistency checked across §§10, 13.2, 13.3 and 12.
- No new empirical screen was required this round: the v5 changes are to the
  evidence plan, and the underlying measurements were taken and published in the
  v4 review.
- All Recorder, filesystem and repository access was read-only apart from this
  review's own three artifacts. No executable, package, helper, automation,
  actuator or live controller change was made. No shadow was implemented or
  deployed, per §17.
