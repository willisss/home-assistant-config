# Session Log — Paired carry design v5 independent closeout re-review

**AI-WRITE-SYNC:** `viridian-tapir-lodestar-9174`

**Timestamp (AEST):** 2026-08-06 20:50:00
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`), read-only
**Previous marker observed:** `cobalt-quokka-almanac-4726` from commit `2d107b7` and `/config/docs/session_logs/20260806_194501_aest__session_log__paired_carry_design_v5_evidence_plan.md`

## Scope

Independent adversarial closeout re-review of paired-carry design v5, per §17 of
that document. Documentation only. No package, helper, script, automation,
entity, decision path or actuator change; no shadow implemented or deployed.

## Protocol checks before first write

- Commit `2d107b7` (not authored by this session) inspected with
  `git show --stat`: no `*PROTOCOL*` or `*CHECKLIST*` file touched, no path
  outside `docs/` and `config/docs/`. Documentation-only claim confirmed by path.
- Predecessor marker `cobalt-quokka-almanac-4726` observed and reported.
- New marker `viridian-tapir-lodestar-9174` verified absent from worktree and all
  commit history, and declared, before the first write.
- §17's required `-v5-rereview-` filename honoured; all four predecessor reviews
  verified present and unmodified (six paired-carry documents now in the tree).
- Commit path-scoped to the three new artifacts. `scripts/sync-ha-down.sh` not
  run (`rsync --delete` would destroy repo-only content under `config/`).

## Outcome

**PASS** for the design contract. **0 P0, 0 P1, 2 P2.**
All four v4 findings verified closed. The design contract is approved.

**PASS is not authorization to build.** The design defers three preconditions,
all still outstanding and all correctly stated in the document itself:

1. the pre-build direct grid-attributed volume screen (§13.3);
2. the bridge redesign as a hard dependency for anything on the sell path (§8.1); and
3. Rich's explicit approval.

Closures verified: §13.3 makes replay authoritative for opportunity frequency and
requires the direct grid-attributed screen with non-empty-series assertions; §14
reduces phase A to two distinct-date measurement-integrity confirmations with the
plan→confirm attrition funnel as its primary output and records the
five-to-seven-week equivalent of the retired gate; §4 derives the five-minute
budget margin from the measured ~2.3 c/kWh residual and labels it one-sigma
policy; §7.1 declares the solar gate pre-buy-only with a replayed
adjusted-headroom counterfactual at the drifted sale start; §§1 and 7.1 state the
P90/P50 policy limitation and lead with the joint 49-of-100 result.

Three things the revision did that were not asked for: it refused to weaken the
lot or anchor contract to make evidence easier; it refused to let the total-charge
upper bound stand in for grid-attributed volume; and it converted the v4 review's
own disclosed screening defect (a bare `except` discarding microsecond-timestamp
rows into a plausible zero) into a contract requirement plus fixture 28.

**P2-1** — §13.3's two-cluster gate does not name the funnel stage it is measured
at. Recomputed under the 48-hour rule: solar-gate survivors give 8 days / 2
clusters; the charge-qualified subset (25 Jul, 28–29 Jul) is *also* 2 clusters, so
the gate passes either way on the retained window. Name the stage anyway.
**P2-2** — sensor states (§10) and replay-harness outcomes
(`insufficient_model_evidence`, `insufficient_measurement_evidence`) form two
namespaces, maintained consistently but never declared.

## Validation evidence

- Canonical/mirror closeout review: `cmp` passed; SHA-256
  `ccdb4f17df6b8bbfd871654e286dff372d47d76e7ba850482df14642a1bc0368`, equal local
  and live. All four predecessor reviews present and unmodified.
- **Mirror/live parity of the design independently verified rather than accepted:**
  canonical, `config/` mirror and live host copy all hash to
  `55cf91972199ecfd30aca01acc618c26f8be25308bae005ec8b205e2c9f93900`.
- Cluster arithmetic recomputed at two funnel stages; outcome-token consistency
  checked across §§10, 12, 13.2 and 13.3.
- No new empirical screen required: the v5 changes are to the evidence plan and
  the underlying measurements were taken and published in the v4 review.
- All access read-only apart from this review's own artifacts. No executable or
  live controller change.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-v5-rereview-20260806.md` (new)
- `config/docs/brain_v4/paired-carry-shadow-design-v5-rereview-20260806.md` (new mirror)
- `config/docs/session_logs/20260806_205000_aest__session_log__paired_carry_design_v5_closeout_rereview.md` (new mirror of this log)

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-v5-rereview-20260806.md` (new, documentation only)
- `/config/docs/session_logs/20260806_205000_aest__session_log__paired_carry_design_v5_closeout_rereview.md` (new)

## Next actions

- Run the pre-build direct grid-attributed volume screen over the retained window
  and publish its funnel; this is the design's own gate and the one genuinely
  open empirical question.
- The bridge coverage redesign remains a hard dependency for any sell-path work.
- Fold the two P2 clarifications in whenever the document is next touched; they
  do not warrant a revision of their own.
- Implementation requires Rich's explicit authorisation.

## Review series summary

| Round | Verdict | Blocking defect | Layer |
|---|---|---|---|
| v1 `ada701e` | FAIL 3/7/6 | singular formula; degenerate maximizer; unsound bridge | arithmetic and contract |
| v2 `a6dbfa1` | FAIL 2/4/5 | lot below instrument noise floor; solar knob reversed | measurement |
| v3 `08adc2d` | FAIL 1/3/3 | gross-PV reservation blocked the primary shape | physical model |
| v4 `f3e9c82` | PASS_WITH_NOTES 0/1/3 | soak gate unreachable at observed rate | evidence plan |
| v5 (this) | **PASS** 0/0/2 | — | — |
