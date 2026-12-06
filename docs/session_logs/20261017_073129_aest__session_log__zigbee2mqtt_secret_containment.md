# Zigbee2MQTT secret-containment session log

- Timestamp: 2026-10-17 07:31:29 AEST
- AI-WRITE-SYNC: onyx-lark-cipher-7319
- Work Item: Azure Boards #444 — Remove Zigbee2MQTT credentials from version control
- Host/context: repository workspace; read-only live `/config` comparison via `ha`
- Scope: remove tracked Zigbee2MQTT operational material that embeds credentials
  or Zigbee network key material; do not alter the running broker, Zigbee network,
  or Home Assistant configuration.

## Baseline

- The repository tracked one active Zigbee2MQTT configuration, three pinned
  configuration snapshots, and three pinned coordinator backups.
- The configuration files contain MQTT credential fields and Zigbee network
  material. The coordinator backups contain network and per-device link-key
  material. Values were not displayed or copied.
- The three pinned configuration snapshots on the live host byte-match their
  local counterparts. The active live configuration differs from the repository
  copy, so no file was synchronized in either direction.

## Actions performed

- Added ignore rules for Zigbee2MQTT operational configuration and pinned
  recovery backups.
- Removed the seven affected files from Git tracking with `git rm --cached`;
  this preserves their local and live copies.
- Did not reload or restart any Home Assistant or Zigbee2MQTT service.

## Files touched

- Local: `.gitignore`
- Git index only, retained on disk: `config/zigbee2mqtt/configuration.yaml`
  and `config/zigbee2mqtt/backups_pinned/*.{yaml,json}`
- Local and live mirror: this session log

## Validation evidence

- Repository tracked-file audit finds no Zigbee2MQTT operational configuration
  or coordinator backup paths after the index change.
- `git check-ignore` confirms every removed operational file is protected from
  accidental re-addition.
- YAML parsing passed for four retained configuration files; JSON parsing passed
  for three retained coordinator backups, without displaying their contents.
- The initial YAML check using Python could not run because its `yaml` module is
  absent in this workspace. Re-ran successfully with the installed Ruby YAML
  parser; no configuration file was modified by either check.
- The first attempt to mirror this log used SFTP-based `scp`, which the Home
  Assistant SSH add-on does not provide. No remote file changed; retried using
  the add-on-compatible legacy secure-copy mode.

## Outcome

PASS_WITH_NOTES — future repository exposure is contained without a live
configuration change. Credentials and key material already committed remain in
Git history and must be handled by a separately approved incident/rotation plan.

Azure Boards #444 is `Active` and records this implementation. Azure Repos
authentication was unavailable when preparing the review handoff, so the branch
was not pushed and no PR was opened; no credential workaround was attempted.

## Next actions

1. Rotate the MQTT credential through a planned broker/Zigbee2MQTT change.
2. Assess whether the exposed Zigbee network and device link keys require a
   mesh migration; do not rotate them in place.
3. Use a controlled history-rewrite plan only after agreeing the affected remote
   repositories, clones, backups, and required force-push coordination.
