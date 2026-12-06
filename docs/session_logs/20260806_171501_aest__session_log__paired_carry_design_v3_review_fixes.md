# Session Log — Paired-carry design v3 re-review fixes

**AI-WRITE-SYNC:** `copper-koala-isobar-4827`

**Timestamp (AEST):** 2026-08-06 16:25:58 (live-host clock)
**Filename-order note:** the immutable predecessor was named `20260806_171500`
although the live host clock had moved back to 16:25. This log uses monotonic
filename timestamp `20260806_171501` so the newest transaction marker remains
the lexically newest canonical session log; the actual clock time is preserved
above rather than rewriting or silently sorting behind the predecessor.
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live
Home Assistant host `ha` (`192.168.1.9`)
**Previous marker observed:** `verdant-pangolin-sextant-2951` from commit
`a6dbfa15d36ef1a26327127881195a5c760a10d9` and
`/config/docs/session_logs/20260806_171500_aest__session_log__paired_carry_design_v2_rereview.md`

## Scope

Revise the paired-carry design contract to address the second independent
review's 2 P0 / 4 P1 / 5 P2 findings. Documentation only. No engine, package,
helper, sensor, automation, service call, dashboard action, decision consumer,
reload, actuator or live controller behaviour was created or changed. No shadow
was built.

## Session Sync Checklist

- **A) Repository identity:** `/Users/rich/HomeAssistant`, Git worktree,
  `origin git@github.com:willisss/home-assistant-workspace.git`, branch `main`,
  starting HEAD `a6dbfa15d36ef1a26327127881195a5c760a10d9`. Pass.
- **B) Canonical docs:** all eight required protocol/current-state/handoff files
  present. Pass.
- **C) Protocol signature:** HEAD and its session log both carried
  `verdant-pangolin-sextant-2951`; observed marker and new unused marker
  `copper-koala-isobar-4827` were reported before the first write; README
  protocol links present. `a6dbfa1` touches no protocol/checklist file. Pass.
- **D) Remote logging path:** `/config/docs/session_logs/` exists; predecessor
  log is readable and was the latest filename before this transaction. The
  first listing attempt used GNU-only `find -printf` on BusyBox and failed
  harmlessly; portable `ls -1 | tail -5` recovered and passed.
- **E) Live baseline:** controller armed `on`; shadow mode `off`; retired v2
  automation absent; data fresh `True`; decision `Self Use`; bridge `SURPLUS`;
  EV effective current `0 A`; export curtailment `off`; export limit `30000 W`;
  friction `0.03`; solar haircut `25%`. Overnight required was `16.37 kWh`,
  slightly above the checklist's approximate 5–15 band but far below its
  explicit 80+ fault threshold; recorded as a note, not an incident.
- Full `scripts/sync-ha-down.sh` was deliberately not run because it uses
  `rsync --delete` and the worktree contains unrelated modified/untracked files.
  Exact predecessor logs, document hashes and destinations were verified
  directly read-only instead.

## Review fixes written

1. **P0-1 / measurement floor:** replaced the 0.25–1.00 kWh range with one
   fixed 4.000 kWh AC-import lot, an eight-SoC-quantum (3.2256 kWh at 40.32 kWh
   capacity) minimum stored-gain signal, no shrink-to-fit, and a separate $1.00
   positive acquisition-cash cap.
2. **P0-1 / confirmation:** corrected the hard anchor to
   `soc / 100 * capacity`; documented the misleading capacity entity name;
   derived reconciliation tolerance from one 0.4032 kWh quantum plus the
   versioned 0.276 kW bias over actual buy duration; required the tolerance to
   remain strictly below the confirmation signal; and replaced the fixed
   30-minute deadline with trailing-30-day nearest-rank P90 + 15 minutes,
   frozen per campaign, with sample gates, a 240-minute ceiling and explicit
   `anchor_cadence_unknown` / `anchor_timeout` states.
3. **P0-2 / solar direction:** removed the second use of
   `brain4_solar_haircut_pct`; named the literal Solcast keys; reserved raw
   `pv_estimate90` with a dedicated 1.0 multiplier; and made the monotonic rule
   executable — more assumed solar can never increase permitted grid buy.
4. **P1-3 / bridge binding:** deleted the fictitious combined-gap quantity.
   The existing numeric `sensor.brain4_bridge_gap_kwh` state is now a labelled
   legacy diagnostic only. Absence of the redesigned combined bridge contract
   is a real `bridge_dependency_blocked` state, so neither variant may assert
   `would_sell` before that dependency lands.
5. **P1-5 / midnight budget:** pinned the shared sell budget to the Brisbane
   buy day, included ordinary ranked minutes from that day, forbade midnight or
   restart resets, clipped the final interval exactly and added terminal
   `budget_exhausted` distinct from `expired`.
6. **P1-6 / replay semantics:** held physical replay on identical recorded raw
   load/PV while re-running the decision under central/P10/P90 forecast inputs;
   renamed outputs to decision robustness and made the profit-confidence field
   explicitly null.
7. Folded in all five P2 notes: documented the deliberately strict row filter,
   exposed unbooked `B*f` friction sensitivity, used literal Solcast keys,
   limited soak claims to accounting/frequency rather than P&L, and replaced
   the stale all-green matrix with a cumulative two-review response matrix whose
   v3 claims remain pending independent verification.
8. Updated `START_HERE.md` and `CURRENT_STATE.md` in both trees so no status page
   can still claim v2 is awaiting its first re-review.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `config/docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `docs/START_HERE.md`
- `config/docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `config/docs/brain_v4/CURRENT_STATE.md`
- `config/docs/session_logs/20260806_171501_aest__session_log__paired_carry_design_v3_review_fixes.md`

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/session_logs/20260806_171501_aest__session_log__paired_carry_design_v3_review_fixes.md`

Remote pre-change backups:

- `/config/docs/START_HERE.md.bak_pre_paired_carry_v3_20260806_162558`
- `/config/docs/brain_v4/CURRENT_STATE.md.bak_pre_paired_carry_v3_20260806_162558`
- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md.bak_pre_v3_20260806_162558`

## Validation evidence

- Canonical/mirror `cmp`: passed for the design, `START_HERE.md` and
  `CURRENT_STATE.md`.
- Markdown fence count in the revised design: 50 in each copy (balanced).
- Independent 4 kWh fixture: `C=$0.2000`, `D=3.5200`, `F=$0.1056`;
  sale-funded `S=2.0373 kWh`, retained `1.4827`; profit carry
  `S=2.5467 kWh`, retained `0.9733`, profit `$0.0764`.
- `python3 config/scripts/brain4_documentation_audit.py`: PASS (63 active
  helpers; 218 documented exact entities).
- `git diff --check` on all six documentation paths: pass.
- Local/live SHA-256 equality:
  - `START_HERE.md`: `0d699ac8422babf4f8b189a40629897c61e8742c767d50d2ce040bbb246cbf9c`
  - `CURRENT_STATE.md`: `516bec511e2e23ac2ffa9e4a510f9ed31614dee23015ab775a31306de35ddbfa`
  - paired-carry design: `ee7e3294cf08e1dd0cd88656c342f3e430b1e2eea42a4a052c6dd192b1c65a63`
- Executable/live-controller delta: none; no HA configuration validation or
  reload was required for documentation-only files.

## Outcome

**PASS_WITH_NOTES.** The requested second-round design fixes are written,
mirrored, published and validated. This is readiness for independent v3 design
re-review only, not authorization to build the shadow or trade.

## Next actions

1. Run the immutable independent v3 re-review prompt in revised §17.
2. Do not implement the engine/package/entities unless that review returns
   `PASS` or `PASS_WITH_NOTES` and Rich explicitly authorises the isolated build.
3. Do not permit `would_sell` or any promotion until the bridge redesign lands
   and passes its own gates.
