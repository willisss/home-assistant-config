# Session log: Frigate backyard phantom "person" (AB#525 follow-up)

AI-WRITE-SYNC: quokka-lattice-ember-6142

- **Timestamp (AEST):** 2026-12-05 21:32
- **Previous marker observed:** lantern-possum-gable-3917 (20261205_074545_aest__session_log__deck_light_feedback_loop.md)
- **Host/context:** Claude Code in HA SSH container; Frigate add-on config at /addon_configs/ccab4aaf_frigate-fa/config.yml (not repo-tracked, so this log is the record).
- **Work item:** AB#525

## Scope
Root cause of the backyard false detections that drove the deck re-lights.

## Findings
- `binary_sensor.backyard_person_occupancy` comes from the Frigate integration. Frigate had saved no backyard events since 2026-11-29 (last real person: 29 Nov 16:50), yet the HA person count flipped 0/1 about every 1-3 min tonight.
- I caught a live in-progress object at 21:25: label person, box x 0-0.16, y 0.04-0.94, top_score 0.76 (threshold 0.72). The box matches a blurry IR-lit object right against the lens on the left frame edge (plant, cobweb or post). The Frigate debug view showed constant motion there.
- Separate issues, not changed: the backyard ffmpeg was crash-looping around 03:21 (RTSP connection timed out); other cameras show hwaccel "Failed to sync surface" errors.

## Actions
- Backup: config.yml.bak_20261205_pre_ab525_backyard_mask (same dir).
- backyard: added motion mask `motion_mask_left_edge` and camera object mask `object_mask_left_edge`, both covering 0,0 0.17,0 0.17,1 0,1.
- Restarted Frigate through its API (/api/restart).

## Validation
- YAML parses. Frigate came back after about 25 s, not in safe mode, and /api/config shows both masks.
- 4-minute watch after the backyard stream resumed (21:26:38): 0 in-progress backyard objects. The HA occupancy stayed off (before the fix: about 10 flips per 30 min).
- A full night has not been observed yet.

## Outcome
PASS_WITH_NOTES. A real person whose feet are in the left 17% of the frame is no longer counted. That strip is mostly lens obstruction; a physical clean or trim of the object is the durable fix.

## Rollback
cp config.yml.bak_20261205_pre_ab525_backyard_mask config.yml, then restart Frigate.
