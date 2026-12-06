# Session log — Tesla Fleet logging and EV writer audit

Date: 2026-07-23 12:58–13:01 AEST  
Mode: logger-only configuration change plus read-only EV control audit  
Actuation: none — no Tesla, inverter, EV helper, automation or charging command was issued

## Request

- Expose Tesla Fleet command errors at a sensible level.
- Determine whether the planned "charging session stays on; 0 A means pause"
  control method has progressed, or whether another automation is clashing.

## Exact change

Target:

- live `/config/configuration.yaml`
- mirrored `config/configuration.yaml`

Pre-change live backup:

- `/config/configuration.yaml.bak_pre_tesla_logger_20260723_125847`
- source and backup MD5 before edit:
  `3f95e09f137242b96b09d95a885d135d`

Added durable logger overrides:

```yaml
homeassistant.components.tesla_fleet: warning
tesla-fleet-api: warning
```

The existing broad `homeassistant: critical` override also affects child
loggers. Its comment was corrected, because the previous statement that other
`homeassistant.*` namespaces retained the default INFO level was false.

This exposes warnings and errors from the HA Tesla Fleet integration and its
declared API library without enabling DEBUG polling noise. Raw successful
command-result diagnostics remain DEBUG-only and should be enabled only for a
short supervised test.

## Validation and live application

- Live post-edit MD5: `afdaacb4892283f98bc3c661067c3f91`.
- `POST /api/config/core/check_config`:
  `{"result":"valid","errors":null,"warnings":null}`.
- Applied live with only `logger.set_level`; no reload or restart.
- Service result: success for
  `homeassistant.components.tesla_fleet=warning` and
  `tesla-fleet-api=warning`.
- Logger introspection now reports Tesla Fleet at `WARNING` (30), previously
  inherited `CRITICAL` (50).
- Tesla Fleet config entry remains `loaded`, not disabled, and reports
  `WARNING`.

## EV writer audit

Active configuration search (excluding backups) found exactly one writer:

- automation id `1778531474733`,
  `automation.ev_smart_apply_recommended_charge_current`
  in `/config/automations.yaml`.

No second active automation writes `number.eva_charge_current` or
`switch.eva_charge`. Shadow packages only read the live entities and remain
isolated.

The active automation is still the old binary path:

- `set_current_needed` requires `recommended > 0`;
- `recommended == 0` sets `stop_needed`;
- stop is performed with `switch.turn_off`;
- start is performed with `switch.turn_on`;
- `number.eva_charge_current` is therefore left at 15 A while stopped;
- the automation uses an unrestricted state trigger on
  `sensor.ev_effective_charge_current` and `mode: restart`.

Live state after the logger change:

- `sensor.ev_effective_charge_current = 0 A`
- `number.eva_charge_current = 15 A`
- `switch.eva_charge = off`
- `sensor.eva_charging = stopped`
- `binary_sensor.eva_charge_cable = on`
- `input_boolean.ev_smart_charging_enabled = on`

Recent traces show repeated runs triggered by
`sensor.ev_effective_charge_current` even while its state remains 0. Because
the trigger has no `from`/`to` restriction, attribute-only refreshes trigger
it; with `mode: restart`, such a refresh can cancel the active 60-second wake
wait. This is an internal retrigger/wait clash, not evidence of another writer.

## Design/document agreement

The hand-authored documentation already matches live state:

- `docs/START_HERE.md`: E3 shadow, E5 designed/not built, E6 not started;
- `docs/brain_v4/ev-amperage-modulation-design.md`: E5 changes the apply path
  to amperage-only; E6 retires `switch.eva_charge`;
- `docs/brain_v4/CURRENT_STATE.md`: automation `1778531474733` is the only EV
  current/switch writer.

Therefore the "always-on session, 0 A pause" improvement has been proven and
designed, but has not been cut over to live actuation.

## Tesla Fleet billing notice

During the session the user supplied a Tesla Fleet API failed-payment notice
dated 2026-07-15. The notice says applications may be disabled if the balance
remains unpaid for 30 days. At 12:56 AEST on 2026-07-23:

- the Tesla Fleet integration was still `loaded`;
- `binary_sensor.eva_status` refreshed to `on`;
- no Tesla system-log error was present.

This is a material future availability risk, but it does not show that Fleet
API access was already disabled during today's failed charging start. Resolve
the balance out of band through the Tesla Developer Dashboard before the
stated deadline.

## Safest next change (not performed)

Treat E5/E6 as a separately approved, supervised cutover. Before migrating the
writer to 0–15 A control:

1. make triggers event-specific and prevent attribute-only refreshes from
   cancelling a wake/command sequence;
2. add the documented fused-plug/drawing-power triggers and tighter backstop;
3. write 0 A on pause and verify via measured TeslaMate current/power, never
   via the optimistic Fleet switch;
4. retain switch control only as a temporary rollback path until a clean soak
   proves E5, then retire it in E6.

