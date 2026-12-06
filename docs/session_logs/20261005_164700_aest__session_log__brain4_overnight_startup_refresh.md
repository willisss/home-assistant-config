# Brain4 overnight load — startup refresh repair

Timestamp: 2026-10-05 16:47 AEST
AI-WRITE-SYNC: birch-saffron-otter-6372
Host/context: Azure-main based repair worktree and live Home Assistant `/config`.
Work Item: https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/422
Scope: Repair the startup refresh gap for `sensor.brain4_shadow_overnight_load`.

## Baseline

Read the Home Assistant operator skill, AGENTS, operating contract, safety
handoff, session checklist, write-sync protocol and session-log protocol.
Observed predecessor marker `cedar-lilac-heron-9047` in commit `813d0b5`.
The `birch-saffron-otter` family was absent from the worktree and history before
this write. The user explicitly requested the repair. The original workspace's
pre-existing dirty and untracked paths were not used or changed.

## Change

`config/packages/brain4_load_shadow.yaml` now defines one automation:
`brain4_overnight_load_refresh_when_ready`.

It runs at HA startup, when the valid night-window predicate changes false to
true, or when the command sensor becomes unknown/unavailable. It waits for a
positive night-window duration and offset in the inclusive 0--24 hour range,
then calls `homeassistant.update_entity` only when the target sensor is unknown
or unavailable. It targets only `sensor.brain4_shadow_overnight_load`; it cannot
write FoxESS, EV, export, light, HVAC, security or other actuator entities.

The existing command sensor still validates its own inputs and retains the
900-second poll cadence. The fix only shortens recovery after a failed initial
startup scan. The package comments were corrected to describe the promoted-live
input and actual availability behavior.

## Validation and deployment

- Candidate hash: `eb6f5981e79d649ecad762a30261abd300ea9e27f2c61277db70747a8a6fb399`.
- YAML diff check passed.
- Isolated HA regression suite against the installed Core version passed 13
  cases: ready/invalid/delayed inputs, minute-update suppression, zero and
  invalid offsets, missing/late target registration, healthy no-op, and one
  recovery after startup waiting. The suite stubbed `update_entity`; it had no
  connection to live entities.
- Live configuration check passed before and after installation.
- Live package backup created before replacement:
  `/config/packages/brain4_load_shadow.yaml.bak_pre_startup_refresh_20261005_095500`.
- Reloaded only `automation`; no Core restart.
- New automation is enabled. Overnight model remains `7.959 kWh`,
  `ev_subtracted=true`, with no error. Consumer reports
  `load_source=shadow_decontaminated`.
- A manual trigger while healthy recorded `last_triggered` and left the model
  sensor's timestamp/value unchanged, proving the healthy no-op guard.

## Failures and recovery

SFTP is unavailable on the HA SSH endpoint, so the initial transfer failed
before any remote change. A second attempt used SSH standard input to a temporary
file. The first install command used unavailable `shasum` and stopped before the
backup/install step; the retry used `sha256sum`, verified the candidate hash,
created the backup, installed it and passed configuration check.

## Files touched

- Local/reviewed: `config/packages/brain4_load_shadow.yaml` and this log.
- Live: the same package, its timestamped backup and this mirrored log.
- Temporary, non-versioned test harness/evidence:
  `/private/tmp/overnight-fix-422/`.

## Outcome

PASS. The model remains healthy and the repair will refresh it as soon as the
window inputs become valid on a future startup, rather than waiting up to 15
minutes. The next natural HA restart is the final operational observation of the
startup path; no restart was induced for this repair.
