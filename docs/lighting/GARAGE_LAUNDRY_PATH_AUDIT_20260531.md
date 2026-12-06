# Garage and Laundry Lighting Path Audit - 2026-05-31

## Outcome

The current live garage and laundry lighting automations remain operational.
The Presence Model shadow controller is not ready for promotion.

## Live Pathways Verified

- Laundry door contact changes turn on the garage ceiling and bench lights.
- Garage roller door changes turn on the garage ceiling and bench lights.
- Garage occupancy changes turn on the garage ceiling light.
- The legacy garage quiet rule turns off the ceiling and bench lights after
  twenty minutes without legacy motion or person occupancy.
- The laundry door light turns on during daylight only from the laundry door or
  deck-stairs person occupancy path.
- The laundry door light turns off after five minutes.
- The lighting dashboard exposes garage, laundry, radar, shadow state,
  countdown, fused-presence, traced-out, hold, and timeout controls.

## Shadow Promotion Blockers

1. `binary_sensor.pm_presence_laundry` references the nonexistent
   `binary_sensor.inside_laundry_person_occupancy`, so laundry presence remains
   off.
2. `binary_sensor.pm_presence_garage` references the nonexistent
   `binary_sensor.inside_garage_person_occupancy`. Other valid garage inputs,
   including the new radar, still allow the fused garage sensor to operate.
3. `binary_sensor.pm_presence_deck` references the nonexistent
   `binary_sensor.deck_stairs_person_occupancy`; the live entity is
   `binary_sensor.deck_stairs_cam_person_occupancy`.
4. `binary_sensor.pm_traced_garage_to_outside_via_laundry_deck` has not fired
   during the observed soak. Its template checks laundry presence only despite
   its name, and the laundry input is currently broken.
5. `sensor.pm_garage_proposed_state` entered `FORCE_OFF_CAP` at
   2026-05-31 13:07 AEST while the real garage lights were still on. The
   sixty-minute cap currently outranks fused presence. That could turn lights
   off while someone is still working in the garage after promotion.
6. The legacy quiet rule does not include the new radar yet. This is acceptable
   while the Presence Model remains shadow-only, but it means radar-only
   occupancy cannot currently extend the live lighting timeout.

## Recommended Repair

1. Replace the missing raw entity references with verified live entities.
2. Redesign traced-out detection as a recent sequence or latch using the
   laundry door, laundry/deck occupancy, and garage quiet transition rather
   than requiring simultaneous template states.
3. Change maximum-on cap handling so active fused presence cannot silently
   force garage lights off. Use notification or a presence-aware fallback.
4. Keep the live legacy writers active and the Presence Model mirror disabled
   until a fresh 24-48 hour soak and walk-through test pass.
5. Test entry and exit through the roller door and laundry door during daylight
   and after dark. The laundry door light is intentionally daylight-only.

## Additional Observation

`light.0x001788010c60ed6b` (Lucia window light) was `unavailable` during this
audit following the earlier Zigbee touchlink/inter-PAN activity. This is
outside the garage and laundry scope but should be checked separately.
