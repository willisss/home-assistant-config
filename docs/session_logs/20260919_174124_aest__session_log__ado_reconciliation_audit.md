# Session log — Azure Repos reconciliation audit

- **Timestamp:** 2026-09-19 17:41:24 AEST
- **AI-WRITE-SYNC:** `auburn-quetzal-lantern-3058`
- **Context:** Azure Boards User Story #377, Task #378; read-only baseline
  reconciliation.
- **Outcome:** **BLOCKED** — no import, policy adoption, repository write,
  deployment, reload, restart, or physical action occurred.

## Findings

- Azure Repos `main` is an unrelated default-README history. It cannot be used
  as a direct import base for the existing workspace.
- The initial HA inventory incorrectly reported `/config` empty after an
  unsupported BusyBox `find -printf` invocation. A later mount check confirmed
  `/config` resolves to `/homeassistant` and contains the expected primary
  configuration files. This record supersedes that specific earlier conclusion.
- A read-only `rsync -anic --delete --delete-excluded` preflight against live
  `/config` produced 957 metadata-only differences. The differences include
  16 package, 563 custom-component and 95 documentation entries, and include
  dirty local `automations.yaml`, `configuration.yaml`, and
  `packages/presence_model.yaml` surfaces. No sync was run.
- The workspace history requires baseline hygiene before import: it has tracked
  archives/backups, paths now covered by ignore rules, and content-pattern
  triage hits. No values were read or recorded, and no credential finding is
  inferred from counts alone.

## Required follow-up

1. Task #379 must produce a reviewed source allowlist and sensitive-history
   remediation plan.
2. A future candidate must compare only selected source paths with live
   `/config`, classify each difference, and exclude dirty work unless its owner
   explicitly includes it.
3. After baseline reconciliation is independently reviewed and merged, adopt
   operating-policy changes through a separate PR. No runtime activation or HA
   deployment is implied.
