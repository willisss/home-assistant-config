# Session Log

- Timestamp (AEST): 2026-05-30 21:16:09 AEST
- Host/context: Local workspace `/Users/rich/Documents/New project`; live Home Assistant `192.168.1.9` via `ssh ha`, Home Assistant MCP, and local app HTTP probes
- Scope: Audit and remediate Sonarr, Radarr, Prowlarr, Bazarr, qBittorrent, and Jellyfin media stack health

## Actions Performed

- Ran the required startup sync checklist and Brain4 live baseline.
- Inventoried installed Home Assistant apps and identified the media stack:
  Sonarr, Radarr, Prowlarr, Bazarr, qBittorrent, and Jellyfin.
- Confirmed all six apps were started and their local web endpoints responded.
- Reviewed Supervisor/container logs and local APIs.
- Found Radarr imports failing because movie and collection metadata still
  referenced retired root `/share/Media/Movies`; live root is `/media/t5/movies`.
- Saved Radarr rollback snapshots under `/config/docs/media_audit/`.
- Updated 14 stale Radarr movie records and 4 stale collection records through
  Radarr's API without moving files.
- Restarted the Radarr app only so cached import objects were rebuilt.
- Verified Radarr health cleared and its queue drained from 5 items to 0.
- Found Prowlarr EZTV failures caused by Cloudflare protection on `eztvx.to`.
- Saved the EZTV rollback snapshot and disabled only EZTV through Prowlarr's
  API; showRSS and The Pirate Bay remain enabled.
- Verified the downstream Sonarr health warning cleared.
- Measured media disk usage and captured remaining application notes.
- Added shared current-state documentation:
  `/config/docs/media/MEDIA_STACK_CURRENT_STATE.md`.

## Failures And Recovery

- A read-only Python formatter used during Radarr inventory failed with a
  quoting-induced `NameError`. Re-ran the same inspection with a simpler
  formatter; no live change had occurred.
- Radarr did not expose an OpenAPI document at `/api/v3/openapi.json`; the
  read-only schema probe returned HTTP 404. Continued with standard Radarr API
  editor endpoints and post-write validation.
- Radarr's collection bulk-editor endpoint returned HTTP 404 after the movie
  metadata update succeeded. Recovered by updating the four collection records
  individually through `/api/v3/collection/{id}` and verifying the result.

## Files Touched

Remote:

- `/config/docs/media_audit/20260530_211300_radarr_movies_before.json`
- `/config/docs/media_audit/20260530_211300_radarr_collections_before.json`
- `/config/docs/media_audit/20260530_211700_prowlarr_eztv_before.json`
- `/config/docs/media/MEDIA_STACK_CURRENT_STATE.md`
- `/config/docs/session_logs/20260530_211609_aest__session_log__media_arr_stack_audit.md`

Local:

- `docs/media/MEDIA_STACK_CURRENT_STATE.md`
- `docs/session_logs/_mirror_from_ha/20260530_211609_aest__session_log__media_arr_stack_audit.md`

## Validation Evidence

- Startup checklist A-E passed.
- Brain4 baseline remained stable:
  - `sensor.brain4_data_fresh=True`
  - `sensor.brain4_decision=Self Use`
  - `sensor.brain4_agrees_with_v2=True`
  - Brain v2 apply automation `off`
  - Brain4 controller armed `on`
- Local endpoint probes:
  - Sonarr `:8989` -> HTTP `307` to its `/sonarr` base path
  - Radarr `:7878` -> HTTP `200`
  - Prowlarr `:9696` -> HTTP `200`
  - Bazarr `:6767` -> HTTP `200`
  - qBittorrent `:8081` -> HTTP `200`
  - Jellyfin `:8096` -> HTTP `302`
- Post-repair:
  - Radarr API health `[]`
  - Radarr queue `0`
  - Sonarr API health `[]`
  - Sonarr queue `0`
  - Prowlarr EZTV `enable=false`
  - Prowlarr health now contains only its upstream version-update notice
  - Bazarr reconnected to Radarr SignalR after Radarr restart
  - qBittorrent API reports 11 torrents and 0 errored torrents
- Media storage:
  - `/media/t5` is `99%` used with `6.9G` available

## Outcome

PASS_WITH_NOTES

The broken Radarr import path and dead EZTV indexer were repaired. Core media
automation is operational. Storage pressure and Bazarr's OpenSubtitles.com
provider error remain open risks.

## Next Actions

1. Free 50-100 GB on `/media/t5`, starting with completed torrents after a
   deliberate retention review.
2. Repair or replace Bazarr's OpenSubtitles.com provider configuration; it is
   currently throttled after HTTP 426 responses.
3. Update qBittorrent and Jellyfin HA apps during a maintenance window.
4. Apply Prowlarr update `v2.3.5.5327` when packaged by the HA app repository.

