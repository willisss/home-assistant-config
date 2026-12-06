# Session Log — Brain4 paired-carry pure engine, fixtures and replay

**AI-WRITE-SYNC:** `lilac-wombat-protractor-8273`

**Timestamp (AEST):** 2026-08-06 20:55:17 (live-host clock)
**Filename-order note:** the immutable predecessor was named `20260806_233000`
while the live host clock was earlier than that filename. This log uses monotonic
filename timestamp `20260806_233001` so it remains lexically newest; the actual
host clock is preserved above.
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live
Home Assistant host `ha` (`192.168.1.9`)
**Previous marker observed:** `cedar-kestrel-sextant-6042` from commit
`6a15d541e36ee1426a64f8666c44fd400ee1dfc4` and
`/config/docs/session_logs/20260806_233000_aest__session_log__grid_attribution_screen_tz_correction.md`

## Scope

Implement the separately approved pure calculation engine, all design-v5 §12
fixtures and the offline historical replay harness for paired carry. Do not
deploy a Home Assistant package, script, helper, entity, state file, automation,
dashboard consumer or actuator path. Run Recorder/archive analysis SELECT-only.
Publish documentation only to the live box and hand the code off for independent
implementation review.

The work remains Brain4: it adds two policy views to the accepted Brain4
accounting contracts and is not a Brain5 controller generation.

## Session Sync Checklist

- **A) Repository identity:** `/Users/rich/HomeAssistant`, Git worktree,
  `origin git@github.com:willisss/home-assistant-workspace.git`, branch `main`,
  starting HEAD `6a15d541e36ee1426a64f8666c44fd400ee1dfc4`. Pass.
- **B) Canonical docs:** all eight required protocol/current-state/handoff files
  present. Pass.
- **C) Protocol signature:** HEAD and its session log both carried
  `cedar-kestrel-sextant-6042`; observed marker and new unused marker
  `lilac-wombat-protractor-8273` were reported before the first repository write;
  README protocol links present. Pass.
- **D) Remote logging path:** `/config/docs/session_logs/` exists and the
  `20260806_233000` predecessor was the newest file before this transaction.
  Pass.
- **E) Live baseline:** controller armed `on`; shadow mode `off`; retired v2
  automation absent; data fresh `True`; decision `Self Use`; bridge `COVERED`;
  overnight required `13.8 kWh`; EV effective current `0 A`; export curtailment
  `off`; export limit `30000 W`; friction `0.03`; solar haircut `25%`. Pass.
- Full `scripts/sync-ha-down.sh` was not run because it uses `rsync --delete`
  and the worktree contains unrelated modified/untracked files.

## Implementation result

Created one pure standard-library engine:

- `config/scripts/brain4_carry_engine.py`

It calculates `sale_funds_purchase` and `profit_carry` from one snapshot and
implements exact interval allocation, fixed-lot planning, measured-delivery
booking, grid-share attribution, hard-anchor confirmation, solar reservation,
taper, reserve, ledger, bridge, budget/hold, restoration, physical propagation,
cluster/funnel reporting, decision-robustness labeling and timestamp evidence.

Created dependency-free fixtures:

- `config/scripts/test_brain4_carry_engine.py`

All 28 required fixture groups passed: **123 assertions, 0 failures**. Two
implementation defects were found and fixed by the suite: 3.999 kWh prospective
capacity could initially borrow the energy tolerance, and equal-price partial
overlaps could initially double-expose physical minutes. The $1 prospective
cash cap is also strict and cannot borrow cash reconciliation tolerance.

Created the SELECT-only JSON replay:

- `scripts/brain4_carry_replay.py`

The harness rejects non-SELECT/CTE SQL, never writes HA/Recorder state and emits
only stdout JSON. It explicitly converts permanent archive DATETIME values as
UTC-naive before Recorder joins.

## Frozen replay result

Run inside Home Assistant Core from two exact ephemeral `/tmp` files, with buy
cutoff `2026-08-06 04:56:47 UTC` and Step-3 profile cursor
`2026-08-06 18:39:59 AEST`. Both temporary files were removed and verified
absent after execution.

Observed perfect-foresight funnel:

- 925 buy snapshots;
- 648 cheap source snapshots / 641 de-duplicated opportunity events;
- 100 observed-cost price candidates across 10 days / 2 clusters;
- 44 executable solar survivors across 5 days / 2 clusters;
- 43 fully-cheap 24.24-minute measurement windows;
- 2 windows at or above 3.950 kWh direct grid attribution, both 29 July; and
- a lossless 641-candidate/641-terminal funnel with no missing, duplicate or
  extra IDs.

The decisive 43-event distributions reproduce the pre-build report to displayed
precision: total charge min/P25/median/P75/max 0/0.0597/0.3338/0.8553/4.3993;
grid-attributed 0/0.0018/0.0042/0.0057/4.3993 kWh. The executable solar stage is
44 versus the earlier ad-hoc report's 46, but both converge to the same 43
fully-cheap windows and the same two successes. The intermediate classification
difference is retained for independent review; no threshold was tuned to hide
it.

For each success (4 kWh at 3 c, later sell 20 c):

- sale-funded purchase sells 1.1280 kWh, retains 2.3920 kWh and models $0
  profit; and
- profit carry sells 1.3271 kWh, retains 2.1929 kWh and models $0.0398 profit.

These are descriptive perfect-foresight outcomes. The adjacent windows are one
opportunity date and cannot be represented as two simultaneously realizable
campaigns.

## Causal evidence result

The as-known physical branch returned `insufficient_model_evidence`, not zero
profit. It published null causal profit, robustness range and confidence
interval because:

1. Amber retention at the frozen cutoff is 19.08 days, below 30;
2. solar archive retention is 14.91 days, below 30;
3. the permanent Amber schema omits exact interval start/end/duration; and
4. causal taper bins require 30 pre-decision days.

This leaves the implementation ready for adversarial review but does not pass
the 30-day replay gate and does not authorize isolated package deployment.

## Files touched

Code and replay:

- `config/scripts/brain4_carry_engine.py`
- `config/scripts/test_brain4_carry_engine.py`
- `scripts/brain4_carry_replay.py`

Canonical documentation and exact mirrors:

- `docs/brain_v4/paired-carry-engine-implementation-20260806.md`
- `config/docs/brain_v4/paired-carry-engine-implementation-20260806.md`
- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- this session log

Live host documentation only:

- `/config/docs/brain_v4/paired-carry-engine-implementation-20260806.md`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/session_logs/20260806_233001_aest__session_log__paired_carry_engine_and_replay.md`

No code file was published to the live host's `/config/scripts` directory.

## Validation

- `python3 config/scripts/test_brain4_carry_engine.py`: PASS=123, FAIL=0.
- `python3 -m py_compile` on engine, fixtures and replay: pass.
- `git diff --check` on all transaction paths: pass before staging.
- canonical/config documentation mirrors: byte-equal.
- `python3 config/scripts/brain4_documentation_audit.py`: PASS (63 active
  helpers; 218 documented exact entities).
- package/automation reference audit: pass; neither active surface references
  the new engine/replay.
- local/live documentation SHA-256 parity:
  - report: `f96886d7ac7c40b8e8241f973039de91b27aebdbb4388f3dbe7572b57aa792df`;
  - `START_HERE.md`: `ee9903310a31bff6d2c1100236a64e73a43614da9a739a372df3a926e917ceed`;
  - `CURRENT_STATE.md`: `dea8a6cd0a3c7bfc960001e18dc9afada7090b617446008b43ffb0d496bca893`.
- executable live-controller delta: none; no configuration validation or reload
  is required for docs-only live publication.

## Outcome and next action

**OFFLINE BUILD COMPLETE; NOT DEPLOYED; INDEPENDENT IMPLEMENTATION REVIEW NEXT.**

The implementation report contains the bounded adversarial review prompt. The
bridge redesign remains a hard dependency for any sell-path evidence. Package,
entity and state-file creation require a later explicit approval after review
and after the causal evidence gaps are resolved or separately accepted.
