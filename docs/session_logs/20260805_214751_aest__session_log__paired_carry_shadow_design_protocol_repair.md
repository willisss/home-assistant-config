# Session Log — Paired carry-shadow design and protocol repair

**AI-WRITE-SYNC:** `teal-cassowary-ledger-4268`

**Timestamp (AEST):** 2026-08-05 21:47:51
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`)
**Previous marker observed:** `karri-tempest-lantern-8125` from `/config/docs/session_logs/20260803_193204_aest__session_log__min_soc_both_to_5pct.md`

## Scope

Document an additional isolated Brain4 shadow that uses paired buy/sell energy accounting to seek an explicit profit, alongside the cash-neutral break-even comparator, and preserve a formal review-session prompt. No automation, package, helper, decision path, actuator, or live controller behaviour changes.

This transaction also repairs an AI write-sync protocol failure discovered after the first local draft was written.

## Protocol failure and recovery

- Failure: the draft was written before running `docs/SESSION_SYNC_CHECKLIST.md`, before reading and announcing the live predecessor marker, and before checking and announcing a new unique marker.
- Failure: the invalid draft marker `amber-wallaby-carry-20260805` was inserted without the required announcement and is retired permanently.
- Failure: the first draft had no matching remote session log or path-scoped commit.
- Recovery: stopped further writes, read all governing protocols, verified repository identity and required files/README links, inspected the five newest live logs, observed `karri-tempest-lantern-8125`, announced the recovery marker `teal-cassowary-ledger-4268`, ran the live baseline, and only then resumed the bounded repair.
- Recovery: the normal full `scripts/sync-ha-down.sh` was not run because its `rsync --delete` behaviour would overwrite or delete pre-existing unrelated dirty worktree content. The required source-of-truth checks were instead performed directly and read-only against the live host. No unrelated local path was changed or staged.

## Actions performed

1. Replaced the invalid marker in both design-document copies with `teal-cassowary-ledger-4268`.
2. Confirmed the canonical and mirror design documents are byte-identical.
3. Ran the repository Brain4 documentation audit.
4. Published the documentation-only design to `/config/docs/brain_v4/` and verified local/live SHA-256 equality.
5. Created this one required remote session log and its local mirror.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-shadow-design-20260805.md` (new)
- `config/docs/brain_v4/paired-carry-shadow-design-20260805.md` (new mirror)
- `config/docs/session_logs/20260805_214751_aest__session_log__paired_carry_shadow_design_protocol_repair.md` (new mirror of this log)

Live host:

- `/config/docs/brain_v4/paired-carry-shadow-design-20260805.md` (new documentation only)
- `/config/docs/session_logs/20260805_214751_aest__session_log__paired_carry_shadow_design_protocol_repair.md` (new)

## Validation evidence

- Required protocol/canonical files: present.
- README protocol links: present.
- Remote session-log directory: present; newest five entries listed successfully.
- Predecessor continuity: live newest marker `karri-tempest-lantern-8125` observed and reported before recovery writes.
- New-marker uniqueness before use: `teal-cassowary-ledger-4268` had no repository occurrence.
- Live baseline: Brain4 armed `on`; shadow mode `off`; data fresh `True`; decision `Self Use`; bridge `SURPLUS`; overnight required `7.43 kWh`; battery friction `0.03 AUD/kWh`; solar haircut `25%`; EV effective current `0 A`; export curtailment `off`; export limit `30000 W`.
- Retired v2 automation entity returned HTTP 404 (absent), consistent with v2 having been deleted rather than left enabled.
- Canonical/mirror design document: `cmp` passed.
- Documentation audit: `PASS: Brain4 documentation contract matches active configuration` (63 active helpers; 218 documented exact entities).
- Live design-document SHA-256: `d76228f97a41ad4425689da2c440b7ad42863599617d3ee569a94fbac6395897`, equal to local canonical file.
- Executable/live controller changes: none.

## Outcome

**PASS_WITH_NOTES.** The requested design artifact is complete and documentation-only. The protocol breach is explicitly recorded and its continuity chain is repaired in this transaction; the breach itself remains part of the permanent record.

## Next actions

- Run a separate review session on the paired carry design before creating any shadow entities.
- In that review, challenge energy-balance math, round-trip loss treatment, cost basis, fees, horizon pairing, anti-churn rules, stale-data behaviour, and promotion gates.
- Do not implement or promote either comparator until the review returns PASS and Rich explicitly authorises implementation.
