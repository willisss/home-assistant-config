# Session log — Tesla DEBUG charge-start canary

Date: 2026-07-23 13:13–13:15 AEST  
Mode: supervised, bounded live canary  
Functional configuration change: none

## Purpose

Temporarily expose Tesla Fleet DEBUG command responses and issue one isolated
charge-start request to distinguish:

- an EV apply-automation clash;
- a Tesla Fleet/API command rejection;
- an optimistic HA switch state with no physical charging.

## Safety envelope

Pre-test:

- fused plug `on`;
- vehicle online `on`;
- charging `stopped`;
- measured Fleet and TeslaMate current/power `0 A / 0 kW`;
- Fleet charge-current setpoint `15 A`;
- home load about `2.36 kW`;
- grid import about `0.02 kW`;
- home battery `61%`;
- Brain4 maximum grid draw `10 kW`;
- Fox work mode `Self Use`.

The single active EV writer,
`automation.ev_smart_apply_recommended_charge_current`, was temporarily turned
off with active actions stopped. This prevented it from cancelling or reversing
the direct Tesla command and made the test diagnostic of the Fleet/vehicle path.

Runtime logger levels were temporarily set to DEBUG for:

- `homeassistant.components.tesla_fleet`
- `tesla-fleet-api`

No persistent logger configuration was changed.

## Test and evidence

At approximately 13:13:48 AEST one direct
`switch.turn_on` was sent to `switch.eva_charge`.

At 13:13:54.492 AEST the Tesla Fleet integration logged:

```text
Command result: {'response': {'result': False, 'reason': 'requested'}}
```

HA immediately presented `switch.eva_charge = on`, but this was not physical
charging. At both the initial 12-second check and the final observation around
13:14:29:

- `sensor.eva_charging = stopped`;
- Fleet charger current/power remained `0 A / 0 kW`;
- TeslaMate charger current/power remained `0 A / 0 kW`;
- Fleet charger voltage remained `2 V`;
- house load did not increase;
- grid import remained near zero.

No second start request was issued.

Tesla's Fleet API vehicle-command documentation defines `requested` for
`charge_start` as: the vehicle has already received a start-charge request. It
is a semantic vehicle response, not proof that charging began.

## Cleanup

At 13:14:51 AEST `switch.turn_off` was issued to normalise the optimistic switch
state. Tesla returned:

```text
Command result: {'response': {'result': True, 'reason': ''}}
```

Post-cleanup:

- switch `off`;
- charging `stopped`;
- all measured charger current/power `0`;
- effective recommendation `0 A`;
- Fleet setpoint unchanged at `15 A`;
- EV apply automation restored `on`;
- EV smart helper remained `on`;
- Tesla logger restored to `WARNING` and verified at level 30.

No inverter command, helper threshold change, configuration reload, or restart
occurred.

## Conclusion

The failed start reproduced with the apply automation disabled. Therefore this
specific failure was **not caused by a second automation writer or by the
apply automation cancelling the command**.

The direct Tesla command reached the vehicle/Fleet path and returned
`result: false, reason: requested`. HA's Tesla Fleet switch nevertheless became
optimistically `on`, confirming again that `switch.eva_charge` must not be used
as evidence of physical charging.

The apply automation's attribute-only retrigger plus `mode: restart` remains a
separate real defect, but it is not sufficient to explain this isolated canary.

The failed-payment notice remains a future availability risk. This response is
not shaped like an authorization/payment failure; that is an inference, not
proof that billing played no role.

## Safest next investigation

Do not repeatedly send `charge_start` while Tesla reports `requested`.

Next, inspect the live vehicle charge-state/schedule data and Tesla app state for
a stuck or pending start request. A later controlled canary should test the
amperage-only path:

1. leave the charging session/power path available;
2. set charging amps to `0`;
3. raise it once to a low bounded value such as `5 A`;
4. verify using Fleet and TeslaMate measured current/power;
5. return to `0 A`.

This directly tests the proposed E5 control surface without relying on the
optimistic start/stop switch.

