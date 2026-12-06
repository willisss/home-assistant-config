# Session log — Garage Lighting V2 design

**Timestamp (AEST):** 2026-09-17 19:12:18 AEST
**AI-WRITE-SYNC:** `topaz-door-vigil-8051`

## Host and scope

- Workspace: `/Users/rich/HomeAssistant`
- Live context: read-only Home Assistant and Zigbee2MQTT inspection
- Work Item: Azure Boards #350, *capture live garage-entry safety logic into
  reviewable source*
- Lane: design only; no live light, radar-setting, or automation action.

## Actions performed

1. Read Work Item #350 and the live-authoritative presence-model package.
2. Inspected the two radar hardware settings and recorded their distinct
   responsibilities, placement, and live baseline: Radar 1 timeout 10 seconds;
   Radar 2 timeout 0 seconds after bridge recovery.
3. Captured the existing door-entry triggers and night entry-required gate as
   non-negotiable V2 behaviour.
4. Added a V2 design covering sensor health, source-aware sessions, radar-only
   suppression, HomeKit/manual action attribution, single-writer ownership, and
   acceptance tests.
5. A first Azure CLI read used an unsupported `--project` argument and failed;
   the Work Item was then retrieved successfully using the configured project
   context. No Azure Boards record was changed in this session.

## Files touched

- Local: `docs/garage-lighting-v2-design.md`
- Local: this session log
- Live: no configuration, radar setting, or physical device state changed. This
  session log will be mirrored to `/config/docs/session_logs/` after commit.

## Validation evidence

- Work Item #350 explicitly covers the live garage entry-prime helper, entry
  automation, and night entry-required gate.
- Live package confirms the laundry and roller-door open transitions, the
  entry-prime helper, and PM Mirror as the sole automatic writer.
- Live radar inspection confirms Radar 1 is 10 seconds and Radar 2 is 0
  seconds; both support 0–180-second hardware timeouts.
- HomeKit attribution is deliberately specified as observer-first because the
  inspected recent automatic switch history did not provide a user context to
  identify HomeKit reliably.
- `git diff --check`: PASS. The commit will be limited to this design and its
  required session log.

## Outcome

**PASS_WITH_NOTES.** V2 is documented and linked to the applicable Work Item.
The design intentionally requires shadow evidence and explicit approval before
device-setting or lighting-controller changes.

## Next actions

1. Review the V2 source-attribution policy, particularly how HomeKit manual
   sessions should end.
2. Implement V2 in a shadow package after live/repository reconciliation.
3. Restore Radar 2's timeout to 10 seconds only as a separate scoped device
   change, then run the stated walk and night-gate tests.
