# Session log — Alarmo night latch automatic reset (AB#510 / AB#511)

- **Timestamp:** 2026-11-18 17:17 AEST
- **AI-WRITE-SYNC:** cobalt-moorhen-trellis-6052 (previous observed: kestrel-quartz-lantern-3817)
- **Host/context:** Claude Code on Rich's Mac; live host `ssh ha` (Supervisor API)
- **Work Items:** AB#510 (User Story, parent Feature 325), AB#511 (Task)
- **Lane:** Production change (approved by Rich in conversation: "deploy")

## Scope

Make `input_boolean.alarmo_night_mode_latched` reset automatically so the
bedtime auto-arm ("Alarmo - Arm night when the house settles dark") is not
blocked after an overnight door-unlock suspension.

## Diagnosis (read-only, live history 2026-11-17 17:00 → 2026-11-18 10:00 AEST)

- 22:37:37 Night armed manually via HomeKit; latch on.
- 04:30:00 daytime reset ran (cleared warning + suspended helpers).
- 04:59:51 back door (`lock.aqara_smart_lock_u100`) unlocked →
  "Temporarily suspend night mode when a door unlocks" set suspended on and
  disarmed Alarmo. Deck camera saw a person 4 s later (household activity).
- 05:03:01 back door relocked; "Re-arm night mode when doors are locked again"
  did not run because its window ends at 05:00:00.
- "Keep night latch aligned" kept the latch on (suspended was on). No other
  automation clears the latch in daytime, so the latch stayed on, blocking the
  next bedtime auto-arm. Alarmo remained disarmed for the day.

## Change

`config/automations.yaml`, automation id `1779055005474`
("Alarmo - Reset bedtime warning and suspend helpers in daytime"):

- Added a `20:25:00` time trigger (inside the existing 04:30–20:30 condition).
- Added an action: if Alarmo is not `armed_night`, turn off
  `input_boolean.alarmo_night_mode_latched`.
- Description updated. No arm/disarm action added.

Repo and live Alarmo latch/suspend/reset blocks were identical before the change
(only unrelated live drift: extra Amy notify in the Night intrusion rule).

## Files touched

- Live: `/config/automations.yaml` (single block replace, asserted exactly one match)
- Live backup: `/config/automations.yaml.bak_20261118_171715_pre_ab510_latch_reset`
- Local: `config/automations.yaml` (same block)
- Session log: this file, local + `/config/docs/session_logs/`

## Validation evidence

- `check_config`: `{"result":"valid","errors":null,"warnings":null}`
- `automation.reload`: HTTP 200
- Live config API for id 1779055005474: triggers `04:30:00`, `20:25:00`,
  `homeassistant start`; new `if/then` latch-off action present.
- Live block byte-identical to repo block (`cmp`).
- Post-deploy state: Alarmo `disarmed`, latch `on`, suspended `on` (expected to
  clear at 20:25 today).

## Rollback

Restore the backup above to `/config/automations.yaml` and reload automations.

## Outcome

PASS_WITH_NOTES

## Next actions

- Confirm at/after 20:25 tonight that latch and suspended are `off` and that the
  bedtime auto-arm can fire (AB#510 acceptance).
- Separate proposal (not implemented): when doors relock after the 05:00 re-arm
  window, move Alarmo to `armed_home`/`armed_away` instead of leaving it disarmed.
- Pre-existing uncommitted changes in `config/automations.yaml` were excluded
  from this commit.
