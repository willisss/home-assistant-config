# Session log: Frigate VAAPI crash loop, front_door and cornford_side (AB#526)

AI-WRITE-SYNC: harbor-wombat-quill-2847

- **Timestamp (AEST):** 2026-12-05 21:50
- **Previous marker observed:** quokka-lattice-ember-6142 (20261205_213200_aest__session_log__frigate_backyard_left_edge_mask.md)
- **Host/context:** Claude Code in the HA SSH container. Frigate add-on config is at /addon_configs/ccab4aaf_frigate-fa/config.yml. It isn't repo-tracked, so this log is the record.
- **Work item:** AB#526 (follow-up to AB#525)

## Findings
- Frigate 0.18.3 on an i5-1135G7 iGPU. Global setting: `hwaccel_args: preset-vaapi`. garage, front_driveway, deck and garage_2 were already set to software decode (`[]`).
- In the 8 minutes after the 21:26 restart, front_door's ffmpeg crashed 7 times and cornford_side's once. Each crash showed `AVHWFramesContext Failed to sync surface`, `hwdownload Failed to download frame: -5` and Input/output error. Before the change, front_door had 7 reconnects in the last hour and connection_quality "poor".
- GPU load was only about 4.5%, so these are driver/VAAPI surface failures, not overload. CPU had headroom: full system about 17%.
- 03:21 backyard RTSP timeout: total camera fps fell to 8.2 for about a minute, and the UniFi Protect `camera.backyard` entity went unavailable at the same time. This was an upstream Protect blip that recovered on its own; nothing to change in Frigate.

## Actions
- Backup: config.yml.bak_20261205_pre_sw_decode_fd_cs (same directory).
- front_door and cornford_side: added `ffmpeg.hwaccel_args: []` (software decode).
- Restarted Frigate through its API.

## Validation
- YAML parses. Frigate came back up, and all 8 cameras were streaming by 21:36:46.
- 10-minute watch from 21:36:46 to 21:46:46: 0 ffmpeg crashes on any camera. All cameras report reconnects 0 and connection quality "excellent".
- After the change: system CPU 14.6% (was 16.9%); front_door ffmpeg uses 11.4% of a core, cornford_side 6.3%. GPU at 0.9%.
- deck_stairs and backyard remain on VAAPI with no errors observed.

## Outcome
PASS.

## Rollback
cp config.yml.bak_20261205_pre_sw_decode_fd_cs config.yml, then restart Frigate.
