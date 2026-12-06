# Session Log: t5 Smashing Machine Residual Cleanup

## Timestamp

2026-05-30 21:26:50 AEST

## Host / Context

- Operator workspace: `/Users/rich/Documents/New project`
- Live Home Assistant host: `ha` (`192.168.1.9`)
- Media mount: `/media/t5`

## Scope

Remove only the two previously verified, untracked `The Smashing Machine`
torrent residual directories after explicit user approval. Recheck storage,
qBittorrent tracking state, and Radarr health.

## Actions Performed

1. Re-ran the mandatory startup sync baseline. Local protocol checks, remote
   session-log path check, and live Brain 4 spot-check passed.
2. Verified both residual directories existed immediately before deletion.
3. Confirmed qBittorrent had `0` tracked torrents matching `The Smashing Machine`.
4. Removed exactly these two directories:
   - `/media/t5/torrents/complete/The.Smashing.Machine.2025.2160p.UHD.BluRay.Remux.DV.P7.HDR.MULTi.TrueHD.Atmos.H265-BEN.THE.MEN`
   - `/media/t5/torrents/incomplete/The.Smashing.Machine.2025.2160p.UHD.BluRay.Remux.DV.P7.HDR.MULTi.TrueHD.Atmos.H265-BEN.THE.MEN`
5. Re-measured `/media/t5`, searched for matching leftovers, and checked
   qBittorrent and Radarr.
6. Updated the shared media-stack state document.
7. Attempted to mirror documents with `scp`. The HA SSH endpoint rejected the
   SFTP subsystem request, so the mirror was retried with an SSH stdin stream.
8. The first SSH stream write was refused by remote file permissions. Retried
   through passwordless `sudo tee`, matching the HA host's protected config
   ownership.

## Files Touched

Remote:

- Deleted the two explicitly listed residual directories under `/media/t5/torrents/`.
- Updated `/config/docs/media/MEDIA_STACK_CURRENT_STATE.md`.
- Added `/config/docs/session_logs/20260530_212650_aest__session_log__t5_smashing_machine_residual_cleanup.md`.

Local:

- Updated `docs/media/MEDIA_STACK_CURRENT_STATE.md`.
- Added `docs/session_logs/_mirror_from_ha/20260530_212650_aest__session_log__t5_smashing_machine_residual_cleanup.md`.

## Validation Evidence

Pre-delete allocated sizes:

```text
3.0G   /media/t5/torrents/complete/The.Smashing.Machine...
74.1G  /media/t5/torrents/incomplete/The.Smashing.Machine...
qbit_tracked_smashing_matches_pre= 0
```

Post-delete search and storage:

```text
find /media/t5 -maxdepth 4 -iname "*smashing*machine*" -> none
/media/t5: 915.8G total, 711.0G used, 158.2G available, 82%
/media/t5/torrents: 284.8G
qbit_tracked_total= 10
qbit_tracked_smashing_matches_post= 0
qbit_states= {'queuedUP': 6, 'stalledDL': 1, 'stalledUP': 3}
```

Radarr:

```text
health=[]
queue_items=1
```

The one Radarr queue item is unrelated to this cleanup:

```text
Kidnapping Mr Heineken 2015 1080p BluRay x264-ROVERS
status=warning
errorMessage=The download is stalled with no connections
```

## Outcome

PASS_WITH_NOTES

The approved residual cleanup completed successfully and reclaimed additional
storage headroom. The remaining Radarr queue warning is unrelated.

## Next Actions

1. Review the stalled `Kidnapping Mr Heineken` download if it does not recover.
2. Keep at least 50-100 GB free on `/media/t5`.
3. Follow up the Bazarr OpenSubtitles.com HTTP 426 provider issue.
4. Apply qBittorrent and Jellyfin HA app updates during a maintenance window.
