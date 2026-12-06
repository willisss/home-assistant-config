# Session Log — Core restart for Brain4 cooldown counter

- Timestamp: 2026-09-07 21:18:44 AEST
- AI-WRITE-SYNC: violet-kestrel-hourglass-2046
- Context: Home Assistant production Core on `ha`
- Outcome: PASS

## Scope

Restart Home Assistant Core at the user's request so the configured
`counter.brain4_apply_cooldown_block_count` is registered.

## Baseline

- `select.fox_work_mode`: `Self Use`
- Brain4 manual override: `Auto`; controller armed; shadow mode off.
- Garage ceiling light: off.

## Action and validation

- Requested a Supervisor-managed Core restart.
- During startup, the Core API briefly returned HTTP 502; this was expected
  while the service was unavailable.
- Core returned successfully. The new cooldown counter exists with state `0`
  and friendly name `Brain4 Apply Cooldown Block Count`.
- Post-restart: FoxESS remains `Self Use`; safety counter remains `1539`;
  garage hard-cap and PM mirror automations are on; ceiling is off; lockout is
  off; garage proposal is `OFF_QUIET`.

## Files touched

- Local and live: this session log only.

## Next actions

- Observe the next garage lighting cycle to confirm the 30-minute cap.
- Interpret the safety counter from its 1539 split baseline and use the new
  cooldown counter for routine anti-chatter skips.
