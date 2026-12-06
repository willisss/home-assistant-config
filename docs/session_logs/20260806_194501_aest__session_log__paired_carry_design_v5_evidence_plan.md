# Session Log — Paired-carry design v5 evidence-plan response

**AI-WRITE-SYNC:** `cobalt-quokka-almanac-4726`

**Timestamp (AEST):** 2026-08-06 17:48:10 (live-host clock)
**Filename-order note:** the immutable predecessor was named `20260806_194500`
while the live host clock was 17:48. This log uses monotonic filename timestamp
`20260806_194501` so the newest transaction marker remains the lexically newest
canonical session log; the actual clock time is preserved above.
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live
Home Assistant host `ha` (`192.168.1.9`)
**Previous marker observed:** `russet-marlin-cadence-8306` from commit
`f3e9c82ecc7b40e41f6cf6218239964695104249` and
`/config/docs/session_logs/20260806_194500_aest__session_log__paired_carry_design_v4_rereview.md`

## Scope

Revise the paired-carry design evidence plan to address the v4 independent
re-review's 1 P1 / 3 P2 notes after its first `PASS_WITH_NOTES` verdict.
Documentation only. No engine, package, helper, sensor, automation, service call,
dashboard action, decision consumer, reload, actuator or live controller
behaviour was created or changed. No shadow was built.

## Session Sync Checklist

- **A) Repository identity:** `/Users/rich/HomeAssistant`, Git worktree,
  `origin git@github.com:willisss/home-assistant-workspace.git`, branch `main`,
  starting HEAD `f3e9c82ecc7b40e41f6cf6218239964695104249`. Pass.
- **B) Canonical docs:** all eight required protocol/current-state/handoff files
  present. Pass.
- **C) Protocol signature:** HEAD and its session log both carried
  `russet-marlin-cadence-8306`; observed marker and new unused marker
  `cobalt-quokka-almanac-4726` were reported before the first write; README
  protocol links present. Commit `f3e9c82` touches no protocol/checklist file and
  no path outside `docs/` / `config/docs/`. All four predecessor reviews remain
  distinct and unmodified. Pass.
- **D) Remote logging path:** `/config/docs/session_logs/` exists; predecessor
  log was readable and the latest filename before this transaction. Pass.
- **E) Live baseline:** controller armed `on`; shadow mode `off`; retired v2
  automation absent; data fresh `True`; decision and inverter mode `Self Use`;
  bridge `COVERED`; EV effective current `0 A`; export curtailment `off`; export
  limit `30000 W`; friction `0.03`; solar haircut `25%`. Overnight required was
  `15.62 kWh`, slightly above the checklist's approximate 5–15 band but far below
  its explicit 80+ fault threshold; recorded as a note, not an incident.
- Full `scripts/sync-ha-down.sh` was deliberately not run because it uses
  `rsync --delete` and the worktree contains unrelated modified/untracked files.
  Exact predecessor logs, document hashes and destinations were verified
  directly instead.

## Evidence-plan fixes written

1. **P1 / authority split:** made retained-history replay authoritative for
   opportunity frequency, opportunity days and cluster distribution. The live
   phase-A soak is now explicitly a measurement-integrity exercise rather than
   an attempt to rediscover sparse frequency evidence in calendar time.
2. **P1 / attrition evidence:** required a lossless candidate-to-confirmation
   funnel, one terminal result per candidate, direct raw-source
   `grid_attributed_buy_kwh`, separate total-charge proxy, source-row/parser
   counts and fail-closed handling of empty or partially discarded series.
3. **P1 / reachable phase A:** replaced the old five-confirmation/two-cluster
   live gate with two distinct-date confirmations that each reconcile grid-share
   attribution, fast and hard anchors, measured delivery and actual cost. Recorded
   that the old gate implied roughly five to seven weeks at the reviewed upper-
   bound event rate and likely longer after direct grid attribution.
4. **P2 / sell-budget margin:** derived the five-minute policy from the reviewed
   ~2.3 c/kWh mid-horizon sell-price residual, reproducing about 3.7 extra sale
   minutes at 9.9 kW, labelled it approximately one-sigma rather than a tail
   guarantee, and required replayed coverage/tail-miss reporting.
5. **P2 / solar timing:** stated that solar reservation is evaluated and retained
   as a pre-buy acquisition justification, never a post-buy veto. Required
   original-versus-actual sale start, window drift and adjusted-headroom
   counterfactual reporting.
6. **P2 / percentile policy and headline:** stated that P90 solar with the
   calibrated Step-3 P50 load profile is deliberate but not uniformly
   conservative, required lower-load and realized-reservation sensitivities, and
   changed the value headline to the joint 49-of-100 pairs over 8 days/2 clusters.
7. Added fixtures for lower-load monotonicity, sale-window drift, margin tail
   misses, microsecond timestamp parsing, non-empty series and funnel
   reconciliation. Updated the cumulative matrix, v5 closeout prompt,
   `START_HERE.md` and `CURRENT_STATE.md` in both trees.

## Command failures and recovery

- The first live-state loop used a non-existent `ha states get` subcommand and
  printed misleading `ABSENT` labels. The stale local SQLite Recorder file was
  also unsuitable. Neither command changed state. Recovery used the documented
  Supervisor REST method after sourcing `/etc/profile.d/homeassistant.sh`; it
  returned the live states recorded above.
- Two local `apply_patch` attempts were rejected before mutation because their
  context did not match line wrapping. Recovery split the same intended changes
  into smaller exact-context patches, then verified all mirrors byte-for-byte.
- The final remote marker check called `rg`, which is not installed on the HA
  host; the same command's SHA-256 checks still completed. Recovery used remote
  `grep` for the marker and repeated the hash/readability checks.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `config/docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- `config/docs/session_logs/20260806_194501_aest__session_log__paired_carry_design_v5_evidence_plan.md`

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/session_logs/20260806_194501_aest__session_log__paired_carry_design_v5_evidence_plan.md`

Remote pre-change backups:

- `/config/docs/START_HERE.md.bak_pre_paired_carry_v5_20260806_174730`
- `/config/docs/brain_v4/CURRENT_STATE.md.bak_pre_paired_carry_v5_20260806_174730`
- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md.bak_pre_v5_20260806_174730`

## Validation evidence

- Canonical/mirror `cmp`: passed for the design, `START_HERE.md` and
  `CURRENT_STATE.md`.
- Markdown fence count in the revised design: 52 in each copy, balanced.
- `python3 config/scripts/brain4_documentation_audit.py`: PASS (63 active
  helpers; 218 documented exact entities).
- `git diff --check` on all six documentation paths: pass.
- All four predecessor reviews exist and have no worktree delta.
- Local/live SHA-256 equality:
  - `START_HERE.md`: `1e816a2f033b0843488afdfb17eb4fa3b85f6ede1842e1e709a6feb6ea102f36`
  - `CURRENT_STATE.md`: `cf528422eb5ce04df74114df72a261c6f0f6e14fda3a741c07ed5d2475c75622`
  - paired-carry design: `55cf91972199ecfd30aca01acc618c26f8be25308bae005ec8b205e2c9f93900`
- Executable/live-controller delta: none; no Home Assistant configuration
  validation or reload was required for documentation-only files.

## Outcome

**PASS_WITH_NOTES.** The v4-review evidence-plan notes are written, mirrored,
published and validated. This is readiness for the short independent v5
closeout re-review only, not authorization to build the shadow or trade.

## Next actions

1. Run the immutable independent v5 closeout prompt in revised §17.
2. Before an isolated package is built, run the direct grid-attributed retained-
   history funnel required by §13.3 and publish the implied time to two live
   confirmations.
3. Do not implement the engine/package/entities unless the closeout returns
   `PASS` or `PASS_WITH_NOTES` and Rich explicitly authorises the isolated build.
4. Keep the redesigned bridge as a hard `would_sell` dependency and treat any
   pre-bridge soak as buy-side/plan-only evidence.
