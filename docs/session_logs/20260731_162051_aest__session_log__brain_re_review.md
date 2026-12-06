# Session Log — Brain4 Update Re-review

**Timestamp:** 2026-07-31 16:20 AEST
**AI-WRITE-SYNC:** `silver-banksia-comet-6841`
**Previous marker observed:** `amber-lantern-quarry-3182` in commit `fcb8661` and
`20260731_155127_aest__session_log__step6a_review_response.md`
**Host/context:** `/Users/rich/HomeAssistant`, live HA `/config`, branch `main`
**Outcome:** `FAIL` for Step 6a whole-path cutover; current live v3 healthy

## Scope

Re-review the Brain4/HA pending improvements after commit
`fcb8661d4e84e6197b3c8de322c611cb2f39460d`, verify the previous review fixes,
re-run the widened evidence, document the result, preserve unrelated user work,
and commit only review/handoff records.

## Baseline

- Session sync checklist A–D passed.
- Prior marker matched the newest commit and newest applicable live/repo log.
- New marker `silver-banksia-comet-6841` was absent from the repository before
  the first write.
- Working tree contained pre-existing modified/untracked EV, Zigbee, TeslaMate,
  Lovelace and older session-log work; none was staged or changed by this review.
- Brain4 armed, shadow mode off, override `Auto`; v3 replacement remained live.
- Live operational/forecast data fresh; recent apply traces stopped normally.

## Actions performed

1. Reviewed commit scope, the Step 6a engine, Python surface, Jinja candidate,
   tests, self-fund caveats and documentation changes.
2. Consulted the Home Assistant best-practices guidance for safe refactoring,
   native helper/template selection, fail-closed inputs and automation patterns.
3. Searched all replacement-shadow and self-fund consumers; confirmed isolation.
4. Ran the 114-test replacement-engine suite and documentation audit.
5. Ran a live Home Assistant configuration check and reviewed health, repairs,
   backup state, Brain posture, logs and traces.
6. Ran the eight-day post-Step-3 widened replay.
7. Extended the replay to 1–31 July (1,463 samples), which found one natural
   `BRIDGE_SHORT` Force Charge request lost under the new horizon semantics.
8. Reproduced that counterexample with a focused 2026-07-17 12:00–14:00 replay.
9. Compared direct Python shadow output with the live entity's exposed
   attributes.
10. Wrote the detailed re-review and refreshed the minimal handoff status.

## Command failure and recovery

The first documentation upload used modern SCP/SFTP transport and failed with
`subsystem request failed on channel 0`; the HA SSH add-on made no target
change. Retried with legacy SCP transport (`scp -O`), which completed
successfully. The staged files were then installed to the four exact paths
listed below and verified by SHA-256.

## Key evidence

- Engine tests: **114 passed**.
- Config check: **valid**.
- Documentation audit: **PASS**, but it does not cover Step 6a design parity.
- Automatic backup `48896b0c`: successful 2026-07-31 15:09 AEST, protected,
  16,385,536,000 bytes, includes HA and recorder database.
- Repairs: zero active and zero dismissed.
- Full-July replay:
  - 1,463 samples;
  - zero temporal coverage failures;
  - 18 bridge-status changes;
  - 27 recorded `BRIDGE_SHORT` Force Charge samples;
  - one of 27 no longer `SHORT` under the new horizon.
- Blocking sample, 2026-07-17 13:01 AEST:
  - price/buy limit $0.11/$0.20;
  - horizon 24.0 h → 0.0 h;
  - bridge required 79.5 → 1.5 kWh;
  - gap +20.0 → −14.5 kWh;
  - status `SHORT` → `SURPLUS`;
  - recorded decision `Force Charge`, reason `BRIDGE_SHORT`, SoC 50%.
- Direct Python output contains the new fault fields, but the live command-line
  entity drops them because its `json_attributes` list is stale.

## Files touched

Repository:

- `docs/brain_v4/pending-improvements-re-review-20260731.md` — detailed review.
- `config/docs/brain_v4/pending-improvements-re-review-20260731.md` — live-doc
  mirror of the review.
- `docs/START_HERE.md` and `config/docs/START_HERE.md` — minimal Step 6a and
  self-fund handoff correction.
- `docs/brain_v4/CURRENT_STATE.md` and mirror — Step 6a replay/verdict correction.
- this new session log.

Live:

- `/config/docs/brain_v4/pending-improvements-re-review-20260731.md`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/session_logs/20260731_162051_aest__session_log__brain_re_review.md`

Temporary review script under `/private/tmp` was not repository content.

## Validation and outcome

The primary freshness and overlap fixes pass. The live controller remains safe
because the candidate is isolated. Whole-path Step 6a cutover fails acceptance
because refill-start timing can collapse bridge reserve at the start of an
active recovery charge.

Additional required fixes are current-price freshness in the combined gate,
true latest-state handling in the Python reference, publication of its new
diagnostics, exact failure-reason propagation, and full canonical/live Step 6a
documentation parity.

## Next actions

1. Keep v3 and existing bridge consumers live.
2. Separate replacement refill-start timing from bridge recovery/survival
   horizon, or hold `SHORT` until reserve is restored.
3. Add the July 17 case as a regression test and require zero lost requests
   across all 27 recorded bridge-recovery samples.
4. Complete the smaller freshness/reference/documentation repairs.
5. Repeat tests, config/doc audits, parity, full-July replay and isolation checks
   before requesting cutover approval.
