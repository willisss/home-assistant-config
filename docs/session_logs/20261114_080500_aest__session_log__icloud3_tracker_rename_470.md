# Session log — iCloud3 rebuild: tracker names and Alarmo presence input (User Story 470)

- **Timestamp:** 2026-11-14 08:05 AEST
- **AI-WRITE-SYNC:** sorrel-canyon-ledger-6153 (previous observed: fennel-ridge-lattice-7419)
- **Work Item:** Azure Boards User Story #470 (parent Feature #325); related Task #416
- **Host/context:** Claude Code on Rich's Mac; live changes through the HA websocket and REST APIs (no `.storage` file edits)
- **Lane:** production repair. Owner: Rich.

## Background

iCloud3 v3.7.7 reported `Amy iPhone 17 ... Not in Apple Acct`; it had no Apple source for Amy's phone, and her Companion app had been silent for about 11 weeks, so `person.amy` was frozen at home. Rich removed and re-imported the iCloud3 devices from the Apple account (about 07:45 AEST). The new devices were `device_tracker.amy_iphone` and `device_tracker.j4c1q71237_2`. iCloud3 then stalled after an error reading its own generated dashboard file (`.storage/lovelace.ic3db_icloud3`, malformed JSON; not touched); `icloud3.action: Restart iCloud3` resumed tracking. Amy was located through iCloud as `not_home`.

## Live actions (Rich asked to "fix the names and trackers")

1. Entity registry renames (36): `j4c1q71237_2` → `rich_iphone17pro` (tracker and 17 sensors); `amy_iphone` → `amy_iphone_17` (tracker and 17 sensors). Rollback map saved in the session scratchpad.
2. `icloud3.action: Restart iCloud3`. iCloud3's repair routine kept `rich_iphone17pro` but reverted Amy's names (`Repaired (×_17)`): it strips a trailing `_<number>` as if it were a duplicate suffix. Amy's entities are therefore `device_tracker.amy_iphone` and `sensor.amy_iphone_*`.
3. `person/update amy`: trackers set to `[device_tracker.amy_iphone]`, replacing a missing watch tracker. Result: `person.amy=not_home`, source `device_tracker.amy_iphone`.

## Source change (this commit)

- `config/packages/alarmo_presence_confidence.yaml`: `device_tracker.amy_iphone_17` → `device_tracker.amy_iphone` (three references).
- `docs/alarmo-behaviour.md`: new entity id and the iCloud3 suffix constraint.

Live and branch copies of the package were byte-identical before the edit. Ruby YAML parse passes; no `amy_iphone_17` references remain in the package.

## Deployment

Not yet deployed; requires Rich's explicit approval because it re-enables automatic Home→Away. Plan: preflight compare live package to the pre-edit branch copy, copy the package, `check_config`, reload template and automation only, verify `sensor.alarmo_presence_confidence` attributes. Rollback: restore the previous package and reload the same domains.

## Outcome

PASS_WITH_NOTES.
