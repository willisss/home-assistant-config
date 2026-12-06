# Session Log: 20260527_074653_aest — Frigate Garage Camera Reposition & Tuning

## Summary
Garage Frigate camera was repositioned from a ceiling-angle view (top 1/8 of frame = ceiling)
to a correct floor-level field of view. Config was tuned and stale zones removed.

## Problem
- Camera was mounted pointing at ceiling - top ~12% of frame was ceiling
- No objects: block existed - Frigate was using hardcoded defaults (threshold 0.50, min_score 0.50, min_area 0)
- Two zones (inside_garage, inside_laundry) had stale coordinates based on wrong camera angle
- Zone inertia was 0 (default) - single-frame detections counted as person present
- Result: laundry fan airflow through drying sheets caused massive false-positive person detections
  (44.8 triggers/hr with fan ON vs 2.3/hr with fan OFF - 19x noise multiplier)

## Changes Made
File: /addon_configs/ccab4aaf_frigate-fa/config.yml

### Removed
- zones: inside_garage and inside_laundry (stale coordinates, wrong camera angle)
- review: required_zones blocks (no zones to reference)
- motion: mask (was masking ceiling strip, no longer relevant)

### Added
- motion.threshold: 30 (was default 25)
- motion.contour_area: 50 (was default 10)
- motion.improve_contrast: true (was default false)
- objects.track: [person]
- objects.filters.person.min_area: 10000 (was 0 - rejects sheet/blob false positives)
- objects.filters.person.threshold: 0.70 (was 0.50 default)
- objects.filters.person.min_score: 0.60 (was 0.50 default)
- objects.filters.person.min_ratio: 0.20 (person must be taller than wide)
- objects.filters.person.max_ratio: 0.80

## Validation
- Frigate restarted healthy
- Camera repositioned physically to correct floor-level view
- User confirmed: visible in frame, detected as person in Frigate debug mode
- No zones required - whole frame detection is sufficient for this use case

## Zigbee Plug Renaming (same session)
Also corrected Zigbee2MQTT device naming which was swapped:
- 0xa4c138bf7788fb68: renamed laundry_door_light (was unnamed)
- 0xa4c138ec66651cd3: renamed laundry_fan (was incorrectly named laundry_door_light)
HA entity registry updated, HA restarted to propagate.
New entity IDs: switch.laundry_door_light, switch.laundry_fan

## Files Touched
- /addon_configs/ccab4aaf_frigate-fa/config.yml (live, backed up before edit)
- /homeassistant/.storage/core.entity_registry (Zigbee plug rename)
- /homeassistant/zigbee2mqtt/configuration.yaml (Z2M friendly_name correction)

## Next Steps
- Soak for 24-48h and compare sensor.garage_person_active_count noise floor vs prior data
- When fan suppression logic is added to presence model, use switch.laundry_fan as the gate
- Optionally add zones + inertia:3 after validating detection quality from new camera position