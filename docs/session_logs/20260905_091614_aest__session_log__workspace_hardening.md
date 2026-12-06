# Session log — workspace hardening

**Timestamp:** 2026-09-05 09:16:14 AEST

**AI-WRITE-SYNC:** `harbor-mango-circuit-9184`

**Host/context:** local `~/HomeAssistant` Git workspace; live Home Assistant
configuration at `/config` was inspected read-only over SSH.

## Scope

Make the existing Home Assistant repository easier and safer to use for mixed
battery-brain, lighting, Zigbee, and experimental work.

## Baseline

- The local workspace already exists at `~/HomeAssistant` and has a GitHub
  remote.
- Both the local workspace and live `/config` have pre-existing changes.
- `automations.yaml` matches between local and live; `configuration.yaml` and
  `scripts.yaml` diverge and must be reconciled deliberately, not overwritten.

## Actions performed

- Added root `AGENTS.md` with project boundaries, safe change lanes, deployment
  rules, and the required write/session-log process.
- Added `docs/devices.md` with the master-bedroom blind identity, recovery,
  calibration, and gradual-open test instructions.

## Files touched

- Local: `AGENTS.md`
- Local: `docs/devices.md`
- Local: `config/docs/session_logs/20260905_091614_aest__session_log__workspace_hardening.md`
- Remote: pending mirror of this session log only; no live configuration was
  changed by this workspace-hardening transaction.

## Validation

- Confirmed packages are already enabled through
  `!include_dir_merge_named packages`.
- Confirmed the write marker family was absent from the working tree and Git
  history before this transaction.
- Preserved all pre-existing local and live configuration changes.

## Outcome

**PASS_WITH_NOTES.** The repository now has concise operating instructions and
a device runbook. The next task is a three-way review of local, live, and Git
versions of `configuration.yaml` and `scripts.yaml`, followed by a deliberate
sync policy.
