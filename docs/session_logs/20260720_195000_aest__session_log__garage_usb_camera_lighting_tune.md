# Session Log: Garage USB Camera and Lighting Tune

**Date:** 2026-07-20 (AEST)  
**Scope:** Frigate USB camera, Home Assistant device placement, garage presence fusion, and lighting limits

## Objective

Reduce expensive garage-light runtime without making the dark garage less usable. Generic camera motion must not activate the lights; dual radar and Frigate person detection remain the occupancy inputs. Add the USB camera as a second garage person detector and enforce a real 30-minute lighting cap.

## Findings Before Change

- The USB camera is a separate Frigate device and exposes `binary_sensor.usb_webcam_person_occupancy`.
- Its recorder history began on 2026-07-15, providing approximately 5.2 days for comparison.
- It produced 110 person episodes. Of those, 101 overlapped either radar or the original garage camera directly, and 109 were corroborated within two minutes.
- A simple five-minute-hold model showed that adding the USB person detector to radar plus the original camera would add only about 0.13 kWh over the observed 5.2-day window.
- Several one-second person events were repeatedly boxed over the hanging garment at the far left of the USB image.
- The old template-based hard-cap state could immediately re-arm after turning the light off while presence remained active, so it was not a durable cap.

## Frigate Changes

Live file: `/addon_configs/ccab4aaf_frigate-fa/config.yml`

The `usb_webcam` camera was tuned as follows:

- Kept detection at 640x480 and 5 FPS.
- Explicitly enabled motion contrast improvement for the dark garage.
- Set the person minimum score to `0.60`.
- Kept the person threshold at `0.70`.
- Set person minimum area to `1500` pixels to reject very small noise while retaining people at the rear of the garage.
- Added a precise person object-filter mask over the hanging-garment false-positive location:
  `0.000,0.680,0.220,0.680,0.220,0.860,0.000,0.860`.

Frigate 0.17.2's built-in validator passed before deployment. After restart, the effective configuration reported the new score, area, mask, and contrast settings. Camera health was 5.1 camera/process FPS with 0 skipped FPS.

## Home Assistant Device Placement

- Frigate device renamed from `Usb Webcam` to `Garage USB Camera`.
- Device assigned to area `garage`, on floor `under_house`.
- Entity IDs were deliberately left unchanged to preserve history and references.

## Garage Presence and Lighting Changes

Files:

- `/config/packages/presence_model.yaml`
- `/config/automations.yaml`

Presence fusion now works as follows:

1. Either `binary_sensor.garage_person_occupancy` or `binary_sensor.usb_webcam_person_occupancy` must remain on for five seconds to assert `binary_sensor.pm_garage_frigate_person`.
2. `binary_sensor.pm_presence_garage` turns on for either sustained Frigate-person detection or either garage radar.
3. Generic Frigate/UniFi frame-motion entities are not inputs.
4. The normal clear window is five minutes.

The hard cap now uses:

- `timer.garage_lights_hard_cap`, default 30 minutes.
- `input_boolean.garage_lights_cap_lockout`.
- `automation.pm_garage_enforce_hard_cap`.

When the ceiling light turns on, a non-retriggering 30-minute timer starts. At expiry, both the ceiling and bench circuits turn off and the lockout remains active until fused garage presence clears. This prevents continuous presence from immediately re-arming the lights. `input_boolean.garage_lights_hold` cancels and bypasses the cap for deliberate manual work.

The model-disabled fallback automations were also updated so they:

- Use fused radar/Frigate-person presence rather than generic motion.
- Use a five-minute clear delay.
- Enforce an unconditional 30-minute cap on both lighting circuits.

## Deployment and Verification

- Live files matched the local repository before editing.
- YAML parsing and whitespace checks passed locally.
- Home Assistant's `homeassistant.check_config` service completed successfully.
- Input booleans, input numbers, timers, templates, and automations reloaded successfully.
- Live values verified:
  - `input_number.garage_max_on_minutes`: `30`
  - `input_number.garage_quiet_minutes`: `5`
  - `timer.garage_lights_hard_cap`: idle, default duration 30 minutes
  - `input_boolean.garage_lights_cap_lockout`: off
  - `automation.pm_garage_enforce_hard_cap`: on
  - Presence model master: on
- A safe two-second timer-only test produced a `timer.finished` automation trace. The ceiling-light-on guard correctly prevented relay actions because both garage lighting circuits were already off.
- Both garage lighting circuits remained off throughout verification.

## Rollback Files

- `/config/packages/presence_model.yaml.bak_20260720_usb_garage_tune`
- `/config/automations.yaml.bak_20260720_usb_garage_tune`
- `/addon_configs/ccab4aaf_frigate-fa/config.yml.bak_20260720_usb_garage_tune`

## Outcome

Status: **PASS**

The USB camera is now identified as a Garage device, its known fixed false-positive location is filtered, both Frigate cameras contribute only sustained person detections, radar remains immediate, generic motion is excluded, normal off delay is five minutes, and the lighting hard cap is a durable 30 minutes.
