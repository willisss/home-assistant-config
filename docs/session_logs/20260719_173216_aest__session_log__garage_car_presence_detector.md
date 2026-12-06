# Session log: Garage car presence "end state" detector (shadow)

**Date:** 2026-07-19 (AEST) · **Scope:** new package `garage_car_presence.yaml` · **Agent:** Claude Code session with Rich

## Purpose
A restart-safe "is the Tesla physically in the garage" signal, to later anchor (a) suppressing the shift-into-gear opener when the car is parked in the driveway, and (b) any auto-close. **Shadow only — nothing consumes it.**

## Why not the Frigate count sensor
Confirmed in Frigate 0.17 source: `frigate/<cam>/<label>` publishes the all-objects count (correctly INCLUDING stationary objects — so it is the right signal in principle), but `activity_manager.compare_camera_activity` publishes **only on change** and `dispatcher.publish` defaults to **`retain=False`**. After any HA restart or Frigate integration reload the count sensor reads 0 while the car sits demonstrably parked, until the count next changes. That is a **false zero that is indistinguishable from "no car"** — the inverse of the retained-MQTT trap, and a fail-OPEN if a door automation trusted it.

## What was built
Package `/config/packages/garage_car_presence.yaml`:
- `sensor.garage_car_detector_raw` — command_line, polls `GET /api/events?camera=garage&label=car&in_progress=1` every 30 s, state = count of in-progress car events. Authoritative *state*, not a missed edge, so correct immediately after a restart.
- `binary_sensor.garage_car_present` — template, `device_class: occupancy`. Explicit `availability:` so a dead detector yields **unavailable, never "off"**.
- `sensor.garage_car_signal_compare` — watch instrument for the shadow period. States: `agree_present` / `agree_absent` / `count_false_zero` / `count_false_positive` / `detector_unavailable` / `count_unavailable`, with attributes carrying the API detector, Frigate count, `plugged_in`, TeslaMate location and roller-door state.

**command_line chosen over the `rest:` platform deliberately:** the rest integration has never been loaded on this instance, so it would require a full HA restart, and a restart resets every `input_number` carrying an `initial:` (the documented biggest operational gotcha). `command_line` was already loaded and supports `command_line.reload`. Applied with `command_line.reload` + `template.reload` — **no restart**.

## Verification
- `homeassistant.check_config` clean (`[]`).
- Live immediately: `detector_raw = 1`, `garage_car_present = on`, `plugged_in = on`, location `home`, door `closed`.
- **Fail direction proven by accident:** during the first (rest-platform) attempt the raw sensor did not exist, and `binary_sensor.garage_car_present` correctly read `unavailable` with compare = `detector_unavailable` — not `off`.
- **The watch instrument is already earning its keep: `sensor.garage_car_signal_compare` = `count_false_zero` right now** — API detector `on` vs Frigate count `0`, exactly the predicted failure, now visible in history instead of having to be inferred later.

## What to watch (3-5 days)
1. Does `count_false_zero` persist until the car next moves, then self-clear? (expected)
2. Behaviour through the **weekly Sunday 04:30 Frigate addon restart** — the scenario most likely to expose the false zero, and the reason the API detector exists.
3. False positives from cars visible through the open roller door; whether `min_area: 80000` needs tuning (zones are the proper fix, deferred until the camera is repositioned).
4. Whether `plugged_in` ever disagrees with the detector while parked.
