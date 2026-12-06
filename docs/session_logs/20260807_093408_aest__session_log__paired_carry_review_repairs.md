# Session Log — Brain4 paired-carry implementation review repairs

**AI-WRITE-SYNC:** `saffron-otter-compass-2841`

**Timestamp (AEST):** 2026-08-07 09:34:08
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live
Home Assistant host `ha` (`192.168.1.9`)
**Previous marker observed:** `basalt-heron-quadrant-5169` from commit
`7ca14034b0168fb139cf269d11f2abc91deca0f1` and
`/config/docs/session_logs/20260807_053250_aest__session_log__paired_carry_implementation_review.md`

## Scope

Perform the bounded repair pass required by the independent implementation
review: close both P1 findings, close or explicitly accept/label all six P2
notes, rerun the pure fixtures and frozen SELECT-only replay, and prepare a short
independent re-review handoff. Keep the work repository-only. Do not create or
deploy a Home Assistant package, helper, entity, state file, automation,
decision consumer, service call or actuator path.

This remains Brain4 paired-carry accounting. It is not Brain5.

## Session sync checklist

- **A) Repository identity:** `/Users/rich/HomeAssistant`, Git worktree,
  `origin git@github.com:willisss/home-assistant-workspace.git`, branch `main`,
  starting HEAD `7ca14034b0168fb139cf269d11f2abc91deca0f1`. Pass.
- **B) Canonical docs:** all eight required protocol/current-state/handoff files
  present. Pass.
- **C) Protocol signature:** predecessor commit and its published session log
  both carry `basalt-heron-quadrant-5169`; new marker
  `saffron-otter-compass-2841` was verified unused and reported before the first
  implementation write; README protocol links present. Pass.
- **D) Remote logging path:** `/config/docs/session_logs/` exists; the published
  `20260807_053250` review log was newest before this transaction. Pass.
- **E) Live baseline:** controller armed `on`; shadow mode `off`; retired v2
  automation absent; data fresh `True`; decision `Self Use`; bridge `SURPLUS`;
  overnight required `9.63 kWh`; EV effective current `0 A` with charge switch
  `off`; export curtailment `off`; export limit `30000 W`; friction `0.03`;
  solar haircut `25%`. Pass.

The first SSH state query used a guessed secret key and returned 401. The
documented in-container Supervisor proxy also returned its previously recorded
401 despite a non-empty token. No state was changed. Recovery used the connected
read-only Home Assistant state interface, which returned all required values and
confirmed the retired v2 entity is absent.

## Implementation actions

### P1-1 — causal scenario propagation

- Bumped the pure engine identifier to `brain4-paired-carry-v2`; no v1 state file
  exists because the engine has never been deployed.
- Added validated sparse schedule merging into a private interval copy per
  central/P10/P90 scenario.
- Physical propagation now applies each selected schedule after self-use,
  bounded by power, headroom, protected floor and RTE, and reports accepted and
  unserved campaign energy.
- Acquisition cost, revenue, friction and counterfactual profit are derived from
  accepted physical energy. Planner-supplied profit cannot enter the published
  robustness range.
- Replaced object identity with value equality over every scenario's
  `(duration_h, load_kw, pv_kw)` series.
- Rewrote fixture 27 with deliberately false planner profits, three divergent
  schedules, three divergent stored outcomes, equal exogenous traces, missing-
  schedule failure, and capacity/floor clamp cases.

### P1-2 — buy-day budget and anti-churn

- `campaign_budget()` now derives and publishes the immutable Brisbane buy date
  from `buy_start`, consumes ordinary ranked minutes only from that date and
  carries cumulative campaign minutes across midnight.
- Budget clipping now requires that pinned budget, preserves every component,
  clips the last interval exactly and never grants a local-midnight reset.
- Active campaign restoration validates the original Brisbane buy date and the
  exact persisted budget identity, so restart cannot regrant minutes.
- Added schedule control implementing the inherited 20-minute hold, 20-minute
  post-exit refractory, 30-minute rank-movement hysteresis and 2 c/kWh active-
  sale exit margin, with immediate safety exits.
- Rewrote fixture 18 across 23:50→00:05 AEST and tested every boundary.

### P2 dispositions

- Closed P2-6 by deriving every later observed stage from one de-duplicated
  opportunity population, with a synthetic latent-hazard regression.
- Closed P2-7 by setting `would_buy: false` for `no_later_sell_candidate` and
  `uneconomic`.
- Closed P2-8 by making replay economics/physical constants CLI inputs,
  publishing them, and removing the unused `brain4_fast_soc_pct` read/gate.
- Accepted P2-3/4/5 as observed-screen limits and made them machine-readable:
  incomplete attrition and flat-power proxy, synthesized 30-minute sell rows,
  and future-fitted Step-3 load data. The Step-3 issue is now a fifth causal
  refusal reason.
- Recorded the independent resolution that 44 solar survivors is correct; the
  ad-hoc 46 omitted the 180-minute freshness gate. No threshold was changed.

## Frozen replay validation

The exact engine and replay were copied to unique temporary paths inside Home
Assistant Core. The replay used cutoff `2026-08-06 04:56:47 UTC` and Step-3
cursor `2026-08-06 18:39:59 AEST`. Database access remained guarded to
`SELECT`/`WITH`; the harness emitted stdout only.

Result: **925 / 648 / 641 / 100 / 44 / 43 / 2**, with a lossless 641-candidate
terminal funnel. The causal branch remains `insufficient_model_evidence` with
five explicit reasons and null causal profit, robustness range and confidence
interval. All three temporary files were removed and verified absent.

## Files touched

Code and tests, repository only:

- `config/scripts/brain4_carry_engine.py`
- `config/scripts/test_brain4_carry_engine.py`
- `scripts/brain4_carry_replay.py`

Canonical documentation and exact mirrors:

- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/paired-carry-engine-implementation-20260806.md`
- `config/docs/brain_v4/paired-carry-engine-implementation-20260806.md`
- `docs/brain_v4/paired-carry-engine-review-fixes-20260807.md` (new)
- `config/docs/brain_v4/paired-carry-engine-review-fixes-20260807.md` (new)
- this session log (new)

Only the four documentation surfaces above and this immutable log are published
to the live `/config/docs/` tree. Engine, fixtures and replay remain absent from
live configuration.

Pre-existing unrelated EV, Zigbee, Lovelace and older-session-log worktree
changes were preserved and are excluded from this transaction.

## Validation evidence

- `python3 config/scripts/test_brain4_carry_engine.py`: **PASS=161, FAIL=0**
  across all 28 required fixture groups.
- `python3 -m py_compile` on engine, fixtures and replay: pass.
- Frozen SELECT-only replay: exact counts and lossless funnel pass.
- Canonical/config documentation mirrors: byte-equal.
- `python3 config/scripts/brain4_documentation_audit.py`: pass (63 active
  helpers; 218 documented exact entities).
- Active package/automation reference audit: no engine or replay reference.
- Engine isolation audit: no file, network, subprocess, database or Home
  Assistant import; no `would_sell: true` path.
- `git diff --check`: pass.
- Executable live-controller delta: none; no configuration validation, reload or
  restart is required for docs-only publication.

## Outcome

**PASS_WITH_NOTES — BOUNDED REVIEW REPAIRS COMPLETE; NOT DEPLOYED.**

Both P1s are closed locally and all P2s are either closed in code or explicitly
accepted as upper-bound/causal limitations. The causal replay gate is still
closed, the bridge redesign is still a hard sell-path dependency, and no package
build is authorized by this transaction.

## Next actions

1. Run a short independent adversarial re-review of this repair commit.
2. Keep the bridge redesign and 30-day causal evidence contracts as hard
   prerequisites.
3. Require separate explicit approval before any isolated shadow package or
   live Home Assistant code publication.
