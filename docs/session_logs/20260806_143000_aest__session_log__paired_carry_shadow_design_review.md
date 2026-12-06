# Session Log — Paired carry-shadow design review

**AI-WRITE-SYNC:** `ochre-goshawk-tandem-7412`

**Timestamp (AEST):** 2026-08-06 14:30:00
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`), read-only
**Previous marker observed:** `teal-cassowary-ledger-4268` from `/config/docs/session_logs/20260805_214751_aest__session_log__paired_carry_shadow_design_protocol_repair.md` (matches the `5cb43ff` commit trailer)

## Scope

Run the independent, adversarial design review requested by §13 of
`docs/brain_v4/paired-carry-shadow-design-20260805.md` (commit `5cb43ff`).
Documentation only. No package, helper, script, automation, decision path,
actuator or live controller change. No shadow implemented or deployed, per the
review prompt's explicit instruction.

## Session Sync Checklist

- **A) Repo identity:** `/Users/rich/HomeAssistant`, work tree true, remote
  `git@github.com:willisss/home-assistant-workspace.git`, branch `main`, HEAD
  `5cb43ff8069e818d0f43a016ec59f1fa29671b33`. Pass.
- **B) Canonical docs:** all eight required files present. Pass.
- **C) Protocol signature:** newest live session log and the HEAD commit trailer
  carry the same marker `teal-cassowary-ledger-4268`; observed marker reported to
  Rich and new marker `ochre-goshawk-tandem-7412` declared (verified: zero
  occurrences in the worktree, zero in all commit history) **before** the first
  repository write. README links to all three protocol docs. Pass.
- **D) Remote logging path:** `/config/docs/session_logs/` present; newest five
  listed successfully. Pass.
- **E) Live baseline:** armed `on`; shadow mode `off`; `data_fresh True`;
  decision `Self Use`; bridge `SURPLUS`; `overnight_required 9.73 kWh` (in the
  sane 5–15 band); friction `0.03`; haircut `25`; `buy_limit 0.20`;
  `min_profitable_spread 0.03`; `replacement_margin 0.05`;
  `required_profitable_sell_price 0.1477`; `expected_replacement_price 0.2083`;
  scorecard `attention`. No incident. Pass.

The full `scripts/sync-ha-down.sh` was deliberately **not** run: its
`rsync --delete` would destroy pre-existing unrelated dirty worktree content and
repo-only session logs under `config/`. Source-of-truth checks were performed
directly and read-only against the live host instead.

## Actions performed

1. Read the design document in full and the ten dependency artifacts named in
   its §13 review prompt.
2. Verified every helper and sensor name cited in the design's §11 against live
   state rather than documentation.
3. Verified the break-even equivalence (P1-4) algebraically and against the
   design's own §2 fixture.
4. Ran a read-only value screen over `amber_forecast_archive` on the live
   Recorder database (937 realized price snapshots, 2026-07-18 → 2026-08-06).
5. Wrote `docs/brain_v4/paired-carry-shadow-design-review-20260805.md` and its
   byte-identical mirror under `config/docs/brain_v4/`.
6. Published both the review and this log to the live host and verified
   SHA-256 equality.

## Review outcome

**FAIL** for the design contract only — do not begin implementation.
3 × P0, 7 × P1, 6 × P2.

- **P0-1** the core sizing formula `buy_cost / (sell_price − friction)` is
  undefined at `sell_price = friction` and sign-inverting below it; measured,
  19.9% of archived snapshots sit at or below friction and 3.8% are negative.
- **P0-2** retained energy is the entire claimed benefit, is never priced, and
  the §5 objective "maximize retained deliverable energy" is strictly increasing
  in buy size — so it always fills the battery (contradicting §5's own
  instruction) and is the only thing controlling position size.
- **P0-3** §7 deletes the ~20 c/kWh replacement veto and substitutes the existing
  bridge, whose semantics `bridge-coverage-redesign-plan-20260801.md` (HEAD~1,
  still unimplemented) documents as unsound.

The economic premise in §1 is nonetheless **correct and empirically supported**.

## Validation evidence

- Canonical/mirror review document: `cmp` passed; SHA-256
  `1c1d9e18f05c1df5170b875dc5dd5244edd5e0e0b3e894593ba6873bac17e5e5`, equal
  local and live.
- Value screen (read-only `SELECT`, live Recorder): 647 snapshots at or below
  `buy_limit`; 100 with a later realized feed-in clearing the profit-carry bar;
  155 clearing the cash-neutral bar; best margin `$0.1959/kWh`; qualifying pairs
  on 8 of 20 days, in two clusters. Stated in the review as an upper bound
  (perfect foresight, no SoC/bridge/solar feasibility, no charge-side wear).
- Executable/live controller changes: none. Shadow entities created: none.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-review-20260805.md` (new)
- `config/docs/brain_v4/paired-carry-shadow-design-review-20260805.md` (new mirror)
- `config/docs/session_logs/20260806_143000_aest__session_log__paired_carry_shadow_design_review.md` (new mirror of this log)

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-review-20260805.md` (new, documentation only)
- `/config/docs/session_logs/20260806_143000_aest__session_log__paired_carry_shadow_design_review.md` (new)

## Next actions

- Rich to decide on the ten "What would make this PASS" items; a revision
  resolving P0-1…P0-3 and P1-4…P1-6 would likely return `PASS_WITH_NOTES`.
- Sequencing: the bridge coverage redesign should be reviewed and landed before
  the carry design's §7 gate can be relied on (P0-3).
- Do not implement or promote either comparator until a revised design returns
  PASS and Rich explicitly authorises implementation.
