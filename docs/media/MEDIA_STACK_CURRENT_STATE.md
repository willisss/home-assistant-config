# Media Stack Current State

Last verified: 2026-05-30 21:26 AEST

## Stack

| App | Status | Notes |
| --- | --- | --- |
| Sonarr | Healthy | API health is empty. Root `/media/t5/tv` is accessible. Queue empty. |
| Radarr | Healthy after repair | API health is empty. Root `/media/t5/movies` is accessible. One unrelated stalled download remains queued. |
| Prowlarr | Working with note | EZTV disabled because Cloudflare protection blocked it. showRSS and The Pirate Bay remain enabled. Upstream Prowlarr update `v2.3.5.5327` is not yet exposed by the HA app package. |
| Bazarr | Running with provider issue | Web endpoint is responsive and Radarr SignalR connection recovered. OpenSubtitles.com returns HTTP 426 and is repeatedly throttled; subtitle fetching needs a provider follow-up. |
| qBittorrent | Healthy with note | API responsive, 10 tracked torrents, no tracked `The Smashing Machine` torrent. HA app update available. |
| Jellyfin | Healthy with notes | Endpoint responsive and media scans complete. HA app update available. Playlist directory warning is non-critical. |

## Radarr Repair

Radarr had 14 of 25 movie records and 4 of 8 collection records pointing to
the retired `/share/Media/Movies` root. The live mount is
`/media/t5/movies`.

The stale records were updated through Radarr's API without moving files.
Radarr was then restarted so cached import objects were rebuilt. Post-restart:

- Radarr health: `[]`
- Radarr queue: `0`
- Sonarr health: `[]`

Rollback snapshots are stored on Home Assistant:

- `/config/docs/media_audit/20260530_211300_radarr_movies_before.json`
- `/config/docs/media_audit/20260530_211300_radarr_collections_before.json`

## Prowlarr Repair

EZTV was unavailable for more than six hours because `eztvx.to` is blocked by
Cloudflare protection and the stack does not run FlareSolverr. EZTV was
disabled through Prowlarr's API. This cleared the downstream Sonarr health
warning while retaining showRSS and The Pirate Bay.

Rollback snapshot:

- `/config/docs/media_audit/20260530_211700_prowlarr_eztv_before.json`

## Storage Risk

`/media/t5` storage pressure improved after removing the tracked
`The Smashing Machine` torrent and, with explicit approval, its two verified
untracked residual directories:

```text
Size     Used     Available  Use
915.8G   711.0G   158.2G     82%
```

Largest top-level directories:

```text
284.8G  /media/t5/torrents
262.4G  /media/t5/movies
163.9G  /media/t5/tv
```

The residual cleanup removed:

```text
74.1G  /media/t5/torrents/incomplete/The.Smashing.Machine...
3.0G   allocated sparse payload under /media/t5/torrents/complete/The.Smashing.Machine...
```

Post-cleanup verification found no remaining `/media/t5` paths matching
`*smashing*machine*`. qBittorrent did not track the residual directories before
deletion and still has no matching tracked torrent afterward.

Do not delete torrents or media automatically. Review completed seeding
torrents and retention policy before cleanup.

## Next Actions

1. Maintain at least 50-100 GB headroom on `/media/t5`.
2. Review the unrelated stalled `Kidnapping Mr Heineken` download if it does not recover.
3. Review Bazarr OpenSubtitles.com HTTP 426 errors and add or repair a subtitle provider.
4. Apply qBittorrent and Jellyfin HA app updates during a maintenance window.
5. Apply the packaged Prowlarr update when the HA app repository exposes it.
