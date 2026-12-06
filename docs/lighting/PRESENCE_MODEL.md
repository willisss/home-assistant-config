# Presence Model Lighting Controller

## Current Status

The Presence Model remains in shadow mode. Do not enable the mirror
automations or turn on `input_boolean.presence_model_active` until the corrected
quiet-window logic has completed a fresh soak.

Live package:

- `/config/packages/presence_model.yaml`

Dashboard:

- `/dashboard-lighting/lighting`

## Scope

The controller proposes state for:

- Garage ceiling and bench lights
- Deck lights

Legacy automations remain authoritative while the master switch is off.

## Promotion Guardrails

The proposal state machine must enforce the configured quiet windows before
promotion:

- Garage: `input_number.garage_quiet_minutes` (normally 8 minutes)
- Garage traced-out path: `input_number.garage_traced_out_minutes` (normally 3 minutes)
- Deck: `input_number.deck_quiet_minutes` (normally 6 minutes)

During the countdown, proposal sensors report `ON_QUIET_WINDOW`. Mirrors act
only on final `OFF_QUIET`, `OFF_TRACED`, or `FORCE_OFF_CAP` states.

Garage mirror actions must target both:

- `switch.garage_ceilinglight`
- `switch.garage_benchlight`

## Garage Radar

The garage Presence Model includes both Zigbee2MQTT mmWave radar occupancy
signals as additional fused inputs:

- `binary_sensor.garage_presence_radar_occupancy`
- `sensor.garage_presence_radar_illuminance`
- `binary_sensor.sensor_garage_presence_radar2_occupancy`
- `sensor.sensor_garage_presence_radar2_illuminance`

The occupancy signals complement the existing camera and motion inputs. They
do not replace the quiet-off, traced-out, or hard-cap guardrails.

The radar devices are assigned to the Garage area. Their tuning controls use
the `number.garage_presence_radar_*` and
`number.sensor_garage_presence_radar2_*` naming patterns. Both raw occupancy
and illuminance values are visible on the Lighting dashboard for calibration.

Deck occupancy automation is gated to after dark. The manual deck wall switch
path remains available independently.

## Cutover Checklist

1. Review at least one fresh overnight shadow period after any proposal logic
   correction.
2. Check garage and deck proposal histories for chatter and unexpected
   `FORCE_OFF_CAP` events.
3. Confirm countdowns expire into final OFF states without early switch
   actions.
4. Disable only the legacy garage writers that conflict with Presence Model
   OFF control. Preserve an immediate garage door/laundry-door turn-on path.
5. Enable `automation.pm_mirror_garage_gated` and
   `automation.pm_mirror_deck_gated`.
6. Turn on `input_boolean.presence_model_active`.
7. Verify garage ceiling, garage bench, deck manual switch, and timeout paths.
8. Record the cutover in `/config/docs/session_logs/`.

## Rollback

1. Turn off `input_boolean.presence_model_active`.
2. Turn off both `automation.pm_mirror_*` automations.
3. Re-enable any legacy garage automations disabled during promotion.
