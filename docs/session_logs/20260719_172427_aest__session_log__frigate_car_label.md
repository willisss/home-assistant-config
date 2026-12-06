# Session log: Frigate car detection on garage camera (shadow)

**Date:** 2026-07-19 (AEST) · **Scope:** Frigate addon config + HA Frigate integration reload · **Agent:** Claude Code session with Rich

## Purpose
Obtain a true "car is physically in the garage" signal — the missing anchor for (a) preventing the shift-into-gear opener firing when the car is parked in the driveway, and (b) any future auto-close. Shadow only: nothing consumes the new signal yet.

## Change
File `/addon_configs/ccab4aaf_frigate-fa/config.yml`, backup `config.yml.bak_pre_car_label_20260719`. Three edits, garage camera block only (lines 69-105), verified by diff:
1. `objects.track: [person, dog]` -> `[person, dog, car]`
2. New `car` filter: `min_area: 80000`, `threshold: 0.65`, `min_score: 0.55`. Parked car measures ~356k px in the 1280x720 frame, so 80k rejects small/partial cars seen through the open roller door (driveway/street) until zones are redrawn after the planned camera move.
3. New `review.alerts.labels: [person]` on the garage camera. **Required**: Frigate 0.17 defaults review alert labels to `[person, car]`, and the garage camera had no review block, so tracking car would have raised an ALERT on every park. Other cameras already pin `[person]`.

Applied via `hassio.addon_restart` (back in ~8 s), then `homeassistant.reload_config_entry` on the Frigate entry `01KFAA7RBQ6ZQTXY4SVA4VEZFQ` to create the new entities.

## Verification
- Effective config confirms track/filter/alert-labels applied; other 7 cameras unchanged.
- Car detected immediately: **top_score 0.967**, bbox ~x4-58% y13-85%, event ONGOING (tracked as stationary), `max_severity: detection` (NOT alert — the review fix works).
- **Inference cost nil as predicted:** detectors 11.56/12.08 ms vs 12.01/11.95 ms before. The COCO-80 YOLOv9 model already classified cars; Frigate was discarding them.
- New entities: `sensor.garage_garage_car_count`, `sensor.garage_garage_car_active_count`, `binary_sensor.garage_garage_car_occupancy`, `image.garage_garage_car` (note the doubled "garage_garage" prefix).

## ⚠️ Finding: the count sensors are NOT restart-safe (fail to a false zero)
All four read 0/off while Frigate internally holds 1 in-progress car event. Cause, confirmed in Frigate source:
- `frigate/<cam>/<label>` publishes `all_objects` (**includes** stationary); `/active` excludes stationary — so the total count IS the right signal for a parked car.
- But `activity_manager.compare_camera_activity` publishes **only on change**, and `dispatcher.publish` defaults to **`retain: bool = False`**.
- The 0->1 publish happened at 17:20:44, before the integration reload at ~17:22, so HA missed it and has no retained value to recover from.

**Consequence: after any HA restart or Frigate integration reload, `sensor.garage_garage_car_count` reads 0 until the count next changes — it can claim "no car" for hours while the car sits parked.** This is the inverse of the retained-MQTT trap. Any future consumer must NOT treat 0 as "no car" without a freshness guard; prefer deriving presence from the Frigate API (`/api/events?camera=garage&label=car&in_progress=1`) via a REST sensor, and/or corroborate with `binary_sensor.eva_teslamate_plugged_in`.

## Shadow review (in 3-5 days)
Check whether the count reliably holds 1 across a parked stint; how it behaves through the **weekly Sunday 04:30 Frigate restart**; false positives from cars visible through the open door; and whether min_area 80000 needs tuning.
