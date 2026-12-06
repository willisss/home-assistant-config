# Session Log — Enable Frigate License Plate Recognition (garage + front_driveway)

1. **Timestamp (AEST):** see filename (20260725_155522)
2. **Host/context:** MacBook -> ssh `hassio@192.168.1.9` (sudo) + Frigate API direct (`http://ccab4aaf-frigate-fa:5000`) + supervisor-proxy REST. Continuation of the same-day garage-departure-automation session. Rich spotted a clean rear-plate shot from the garage camera snapshot and asked to enable LPR there and on the driveway camera.
3. **Scope:** `/addon_configs/ccab4aaf_frigate-fa/config.yml` — added a global `lpr:` block, added `car` to `front_driveway`'s tracked objects (garage already tracked `car` since 19 Jul).

## What changed

- New top-level `lpr:` block: `enabled: true`, `known_plates: {Eva: ["632 GU9", "632GU9"]}`, `match_distance: 1`. Left `detection_threshold`/`recognition_threshold`/`min_area`/`model_size`/`device`/`format` at Frigate defaults — deliberately did not set a `format:` regex, since an overly narrow validator would silently reject genuine reads (same failure shape as the `ha-yaml-traps` "plausible fallback" pattern).
- `front_driveway`: `objects.track` gained `car`; added a `car` filter block (`min_area: 4000`, `threshold: 0.60`, `min_score: 0.50`) so LPR has an object to crop from (LPR only runs on tracked `car`/`motorcycle` objects, confirmed from Frigate docs). Marked the filter values provisional in a config comment — unlike garage's `min_area: 80000` (measured from an actual parked-car pixel area on 19 Jul), there was no car in frame to measure on this camera; 4000 is a guess based on eyeballing that background street-parked cars in the current snapshot are ~1-2k px, to reject those while keeping anything on the actual driveway.
- `review.alerts.labels` on both cameras was already explicitly `[person]` before this change (front_driveway already had that guard from its original build) — confirmed this still holds post-deploy, so tracking `car` does not trigger the "Frigate 0.17 defaults alert labels to `[person, car]`" footgun documented in `garage-auto-open` from the 19 Jul build.

## Files touched

- Remote: `/addon_configs/ccab4aaf_frigate-fa/config.yml` (backed up first to `config.yml.bak_pre_lpr_20260725_1552`)
- Not synced to the git repo — this file lives outside `/config/` so `sync-ha-down.sh` doesn't reach it (same as the 19 Jul car-detection change; only pinned June backups of this file exist in-repo, under `config/backups_pinned_audit/`, unrelated to this session).

## Validation evidence

- New config validated with `yaml.safe_load` on the box before deploy.
- Deployed via `sudo cp` into place, then `hassio.addon_restart` on `ccab4aaf_frigate-fa`.
- Post-restart `GET /api/config` confirms the loaded config: `lpr.enabled: true`, known_plates present, `front_driveway.objects.track` includes `car`, filter values match what was written.
- `docker logs addon_ccab4aaf_frigate-fa` in the 30s after restart: no errors, no LPR-related messages (nothing to report yet — no plate has crossed either camera since deploy).
- Confirmed `garage.objects.track` and both cameras' `review.alerts.labels` unchanged (`[person]`) post-restart — no alert-spam regression.
- Reloaded the Frigate HA integration config entry (`01KFAA7RBQ6ZQTXY4SVA4VEZFQ`) for good measure; no Frigate errors in `docker logs homeassistant` afterward.

## Outcome

`PASS_WITH_NOTES`. Config deployed and confirmed loaded; feature is entirely unexercised so far (no car has passed either camera since restart).

## Next actions

- Garage camera: expect this to work well — the reference snapshot (632 GU9, rear plate, dead-on, ~380x185px crop) is well above Frigate's LPR minimums.
- `front_driveway` camera: angle is a genuine open question. Live snapshot at deploy time showed an empty driveway with only tiny, distant street-parked cars in frame (high, wide/fisheye-ish mount) — no example of an actual car passing close to this camera exists yet to judge whether the plate will be legible or how much fisheye distortion affects it off-center. Watch the first few real car-tracked events on this camera specifically for: (a) whether `car` events fire at all with `min_area: 4000` (may need lowering if the property-driveway car area turns out smaller than guessed, or raising if street traffic noise is high), (b) whether LPR gets a usable crop at all given the wide-angle mount.
- Tune `front_driveway`'s `car` filter (`min_area` in particular) once a few real events land — same "shadow first, tune with real data" pattern already used for the garage detector.
- `known_plates` only has Eva's plate (632 GU9) — Rich's own car's plate isn't wired in; add if/when there's a use for recognizing it specifically.

## Addendum (same session, ~16:05 AEST) — front_driveway detect resolution bumped for LPR

Rich supplied two real driveway snapshots (3840x2160 native) with the car actually in frame. Cross-checking those against the deployed config revealed a problem: Frigate has no `record` role configured on any camera (only `detect`), so LPR necessarily crops from the same low-res `detect` frame the object detector uses — not from these high-res originals. Scaled the plate bounding box in both reference frames down to the then-current `front_driveway.detect: 1280x720`:
- Close position (car near top of driveway): ~100x35px plate crop — clears Frigate's 1000px LPR min_area, but modest.
- Farther position (mid-driveway): ~38x16px — under the minimum, likely never attempted.

Rich chose to bump `front_driveway.detect` from 1280x720 to 1920x1080 (2.25x the pixels, still well under the native 3840x2160 source so no upscaling). Rescaled `objects.filters` on that camera by the same 2.25x factor so person/dog/car real-world detection sensitivity is unchanged, not just made more lenient: person min_area 9000->20250, dog min_area 1500->3375 / max_area 80000->180000, car min_area 4000->9000 (still the provisional, unmeasured value from the earlier LPR change, now just rescaled).

**Correction to my own earlier framing:** I told Rich this would cost "~2.25x more GPU inference load." That's not quite right — Frigate's object detector has a fixed model input size (`model: width: 320, height: 320` top-level, independent of any camera's `detect.width/height`), so GPU inference cost per frame does not scale with this change. The real cost is ffmpeg decode/scale work (3840x2160 -> 1920x1080 instead of ->1280x720), which is comparatively cheap and hardware-accelerated here (`hwaccel_args: preset-vaapi`). Post-restart stats: `ov_0`/`ov_1` inference_speed ~28.5-28.8ms, front_driveway detection_fps 7.77 (camera running at 8fps) — healthy, no errors in logs, camera processor started cleanly.

### Files touched (this addendum)
- Remote: `/addon_configs/ccab4aaf_frigate-fa/config.yml`, backed up first to `config.yml.bak_pre_driveway_1080p_20260725_1605` (in addition to the earlier `config.yml.bak_pre_lpr_20260725_1552`).

### Outcome
`PASS`. Deployed, validated via `/api/config` and `/api/stats`, no errors. Object filter rescaling was verified by cross-checking the live-loaded `/api/config` values match the intended 2.25x-scaled numbers exactly.

### Next actions (supersedes/extends the earlier LPR log's next-actions for front_driveway)
- Watch the first real car transits at 1920x1080 to confirm LPR now gets usable reads even at moderate distance, and re-tune `car.min_area` (currently 9000, still unmeasured) once a real car bounding box is observed.
- If detector inference_speed or any camera's fps trends down over the following days, revisit whether the ffmpeg decode load from this bump is a factor — but nothing in tonight's stats suggests a problem.
