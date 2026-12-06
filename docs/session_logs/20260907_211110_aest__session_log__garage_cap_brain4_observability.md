# Session Log — garage cap and Brain4 observability

- Timestamp: 2026-09-07 21:11:10 AEST
- AI-WRITE-SYNC: indigo-finch-sundial-7319
- Context: Home Assistant repository and production `/config` on `ha`
- Outcome: PASS_WITH_NOTES

## Scope

1. Correct the unintended overnight garage-ceiling-light run without adding a
   second garage-light writer.
2. Separate normal Brain4 anti-chatter cooldown skips from true Force Charge
   safety interventions and trace recent unaudited `Back-up` readbacks.

## Baseline and forensic evidence

- The garage ceiling circuit was already `off` at the start of this session;
  bench and bikes circuits were also off. The active presence model used a
  retriggerable 30-minute `delay_off`, so a persistent/noisy raw source could
  renew the on period indefinitely.
- Recorder MariaDB showed 1 September `Back-up` at 12:03:39 for 30 seconds with
  no service/automation parent context. On 5 September, `Back-up` at 15:54:22
  lasted 70 ms and shared the exact Brain4 context/parent of the immediately
  following valid `Feed-in First` `select.select_option` call. Both are Modbus
  readback artefacts, not a second writer.
- The active-config work-mode writer remains `brain4_apply.yaml` only.

## Changes

- Restored the configurable 30-minute, non-retriggering garage hard cap. At
  expiry it latches `FORCE_OFF_CAP` until fused presence clears. `PM Mirror -
  Garage (gated)` remains the sole writer for ceiling, bench and bikes circuits;
  manual Hold cancels/bypasses the cap.
- Added `counter.brain4_apply_cooldown_block_count` and moved normal cooldown
  increments to it. `counter.brain4_apply_safety_block_count` now records only
  Force Charge requests refused or returned by a safety gate.
- Updated the Brain4 dashboard source, snapshot tool, current model/current
  state, helper inventory and generated interface reference.

## Files touched

- `config/packages/presence_model.yaml` (local user camera-source edit preserved;
  production patch retained its live camera source)
- `config/packages/brain4_apply.yaml`
- `config/scripts/build_dash.py`, `config/scripts/brain4_shadow.json`
- `dashboards/brain4_shadow.build.py`, `dashboards/brain4_shadow.json`
- `scripts/brain4_snapshot.ps1`
- `docs/brain_v4/{BRAIN4_INTERFACE.md,CURRENT_MODEL.md,CURRENT_STATE.md,HELPER_INVENTORY.md}`
- matching `config/docs/brain_v4/` mirrors and this session log

## Validation and deployment

- Candidate marker family was absent from the worktree and git history.
- Both package YAML files parsed with Home Assistant's YAML parser.
- `hass --script check_config -c /config` passed after deployment.
- `input_boolean.reload`, `input_number.reload`, `timer.reload`,
  `template.reload` and `automation.reload` each returned HTTP 200.
- `counter.reload` returned HTTP 400 because this build has no such service;
  the configured cooldown counter will appear on the next planned Core restart.
  No restart was performed. The pre-existing safety counter's corrected runtime
  behavior is loaded now. Its deployment baseline was 1539 and includes the old
  mixed cooldown/safety history; only later increments are safety-only.
- Readback after reload: garage ceiling `off`, cap lockout `off`, garage proposal
  `OFF_QUIET`, countdown `0`; both PM mirror and hard-cap automations are `on`.
- `brain4_documentation_audit.py --write`, the audit read pass and the 10
  scorecard unit tests passed. `git diff --check` passed.
- The initial `ha core check` host CLI returned unauthorized; the documented
  container-native configuration check was used successfully instead.

## Rollback and next actions

- Pre-deploy package backups are retained inside the Home Assistant container at
  `/tmp/presence_model.pre_indigo-finch-sundial-7319.yaml` and
  `/tmp/brain4_apply.pre_indigo-finch-sundial-7319.yaml`. Rollback is restore
  the relevant file followed by the same narrow reloads.
- At the next normally scheduled Core restart, confirm
  `counter.brain4_apply_cooldown_block_count` exists and the dashboard card is
  populated. Do not restart solely to create this observability counter.
- Watch the next garage use and confirm the hard-cap countdown begins once and
  the lights turn off at the configured cap unless manual Hold is on.
