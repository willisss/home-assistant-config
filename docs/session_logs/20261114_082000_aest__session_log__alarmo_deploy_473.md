# Session log — Alarmo Night-camera deployment, Alarmo-only (Task 473)

- **Timestamp:** 2026-11-14 08:20 AEST
- **AI-WRITE-SYNC:** thistle-beacon-harrow-2864 (previous observed: sorrel-canyon-ledger-6153)
- **Work Item:** Azure Boards Task #473 (parent User Story #414); source review Task #415, PR 37
- **Host/context:** Claude Code on Rich's Mac; live via `ssh ha` and the Supervisor API
- **Lane:** production change. Owner: Rich. Explicit approval: Rich, in session ("approved to proceed", then approved the deploy command).

## Approach

`azure/main` could not be deployed: its `automations.yaml` lacks live-only automations (kitchen outdoor-light hold, Halloween front-porch trigger) and its `configuration.yaml` lacks the live `http:` block. The candidate was therefore built from the current live files plus only the Alarmo hunks of the reviewed change. Live `automations.yaml` and `configuration.yaml` were byte-identical to GitHub `work-item/469-live-reconcile` HEAD. Hunk selection: 9 Alarmo hunks kept, 8 garage hunks (Task 419) excluded, none mixed.

## Deployed differences (per-automation comparison, live vs candidate)

| Change | Item |
|---|---|
| Changed | `1768825310921` Night sustained critical person (5s): six approved zones (+deck stairs, +back gate), sets `input_boolean.alarmo_night_camera_trigger`, zone-naming message, Rich-only (absent `notify.amys_iphone_17` removed) |
| Changed | `1768825735534` Night de-escalation: the same six zones only, gated on the marker, clears the marker |
| Added | `1768825735535` Clear the Night camera marker whenever Alarmo leaves `triggered` |
| Changed | `1778460691291` legacy presence writer `initial_state: false` (already off live) |
| `configuration.yaml` | `input_boolean.alarmo_night_camera_trigger` (`initial: false`) |

No other automation or configuration differed. Garage, kitchen-hold, Halloween and `http:` content unchanged.

## Validation

- Preflight immediately before write: live unchanged since fetch. All six zone sensors exist (all `off`). Alarmo `armed_home`.
- Ruby YAML parse; 88 automations, no duplicate ids.
- Backups: `/config/automations.yaml.ai_20261114_473`, `/config/configuration.yaml.ai_20261114_473`.
- `check_config`: valid. Reloaded `input_boolean` and `automation` only.
- Post-reload: marker `off`; Night trigger, de-escalation, marker-clear, trigger-source notification and confidence-layer automations `on`; legacy presence writer `off`; Alarmo `armed_home`. The orphan `automation.alarmo_clear_night_camera_trigger_marker` rebound. Remaining unavailable automations are four pre-existing orphans.
- No alarm operation or physical test performed.

## Rollback

Copy both `.ai_20261114_473` backups over the live files; reload `input_boolean` and `automation`.

## Drift after this deployment

- Live now has the Alarmo changes but not the `azure/main` garage changes (Task 419).
- `azure/main` still lacks the live-only automations and `http:` block; reconcile before any whole-file deployment.
- `notify.amys_iphone_17` remains in `1769341941077` (Frigate - Critical Alert) and `1770596011529` (Grid is unavailable); Amy's endpoint is pending Task 416.

## Outcome

PASS.
