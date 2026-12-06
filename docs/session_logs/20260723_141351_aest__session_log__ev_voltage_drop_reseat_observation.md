# Session log — EV voltage-drop fault and cable reseat observation

Date: 2026-07-23 14:05–14:13 AEST  
Mode: read-only observation after user physically reseated the charge cable  
Actuation/configuration change: none

## User-supplied vehicle evidence

Tesla touchscreen photographs showed:

- active `BMS_a174` — **Unable to charge; disconnect and retry**;
- `PCS_a053` at approximately 10:25 and 11:30 — **Charge rate reduced;
  unexpected voltage drop**;
- `PCS_a054` at approximately 11:30 — **Charging stopped due to large
  voltage drop**;
- the vehicle guidance: remove extension cords / have wiring inspected;
- before reseat: stopped, `0/15 A`, `2 V`, `0 kW`;
- after reseat: physically charging at `15/15 A`, approximately `211 V` and
  `3 kW`.

The user physically disconnected and reseated the charge cable. The active
unable-to-charge latch cleared and charging resumed.

Tesla's official troubleshooting documentation says `PCS_a053/a054` indicate
that the onboard charger detected a large/unusually large voltage drop.
Likely causes include charging equipment, outlet/building wiring, a circuit
that cannot support the requested current, or another large load on the same
branch. Because this occurred multiple times at the normal charging location,
Tesla recommends an electrician inspect the installation and considering a
lower charging current or installation upgrade.

Reference:
https://www.tesla.com/ownersmanual/model3/en_us/GUID-9A3F0F72-71F4-433D-B68B-0A472A9359DF.html

## Live HA and Recorder evidence

Recorder chronology:

- 14:05:32 — fused plug changed `on -> off`;
- 14:05:48 — fused plug changed `off -> on`;
- 14:05:48 — TeslaMate actual current first reported `2 A`;
- 14:05:59 — TeslaMate reached `15 A`, power `3 kW`;
- 14:06:40 — a short return to `0 A / 0 kW`;
- 14:06:57 — Fleet charging state changed to `starting`, voltage `234 V`,
  and `switch.eva_charge` changed to `on`;
- 14:07:08 — TeslaMate returned to `14 A / 3 kW`;
- 14:07:29 — TeslaMate reached `15 A`;
- 14:07:30 — `switch.eva_charge` changed to `off`;
- measured TeslaMate charging continued at `15 A / 3 kW`.

At the 14:12 read-only check:

- `binary_sensor.ev_plugged_fused = on`;
- `sensor.eva_teslamate_charger_actual_current = 15 A`;
- `sensor.eva_teslamate_charger_power = 3 kW`;
- `sensor.eva_charging = starting`;
- `switch.eva_charge = off`;
- `sensor.ev_effective_charge_current = 0 A`;
- `number.eva_charge_current = 15 A`;
- EV apply automation and EV smart helper both remained `on`;
- home load approximately `4.27 kW`;
- grid import approximately `0.014 kW`;
- home battery `65%`;
- Fox work mode `Self Use`.

The Fleet voltage reading and the vehicle's 211 V display were not sampled
simultaneously enough to calculate a defensible circuit voltage drop, but both
the vehicle alerts and the under-load display warrant treating the electrical
issue as real rather than a software artefact.

## Conclusions

1. The earlier Tesla Fleet `reason: requested` response is explained by a
   vehicle-side charging fault/pending start condition. Reseating the cable
   cleared the immediate latch.
2. This was not a Tesla Fleet billing/authentication failure.
3. Physical charging is real after reseat; TeslaMate confirms it.
4. The live control path is not safe to verify via `switch.eva_charge`.
   It read `off` while the car continued to draw 15 A / 3 kW.
5. The current automation also fails closed-loop intent: effective recommendation
   is 0 A while physical charging continues at 15 A. Its stop policy depends on
   the unreliable Fleet switch and does not write 0 A.
6. The repeated voltage-drop alerts are an electrical-installation concern,
   independent of the HA control defect.

## Safety and next steps

- Do not infer that one successful reseat proves the circuit is sound.
- If the alert recurs, charging equipment becomes hot, or there is smell,
  discolouration or noise, stop charging and isolate the circuit safely.
- Because `PCS_a053/a054` occurred repeatedly at the normal location, arrange
  inspection of the EVSE/outlet, terminations, branch wiring and supply
  connection under load by a licensed electrician.
- Until inspected, a lower bounded current is the conservative operating choice.
- For HA, prioritise E5 amperage-only actuation: write 0 A to stop/pause and
  verify against measured TeslaMate current/power. Do not use the Fleet switch
  for control truth.

