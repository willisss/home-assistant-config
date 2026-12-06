# Session log — Tesla voltage alerts correlated with FoxESS

Date: 2026-07-23 14:13–14:18 AEST  
Mode: read-only Recorder correlation  
Actuation/configuration change: none

## Question

Do the Tesla `PCS_a053` / `PCS_a054` voltage-drop warnings at approximately
10:25 and 11:30 align with the voltages and loads recorded by FoxESS?

## Answer

**Yes.** The two warning periods align strongly with FoxESS whole-site voltage
sags under high grid import. The data also shows a separate additional voltage
drop between the Fox measurement point and the car/charging branch.

## 10:25 warning sequence

At 10:24:59, before the load ramp:

- Fox grid voltage: `226.5 V`;
- Fox EPS voltage: `226.1 V`;
- grid import: `0.017 kW`;
- home load: `0.801 kW`;
- battery charging: `1.025 kW`;
- PV: `1.809 kW`.

At 10:25:20:

- Fox changed to `Force Charge`;
- TeslaMate reported car current `4 A`, then `11 A` six seconds later.

By 10:29:25–10:29:29:

- car reported only `196 V`;
- Fox grid voltage: `211.4 V`;
- Fox EPS voltage: `210.7 V`;
- independent household voltage sensors fell to approximately `208–213 V`;
- grid import: `11.288 kW`;
- battery charging: `8.168 kW`;
- home load: `4.921 kW`;
- PV: `1.749 kW`.

At 10:29:58 Fox remained at `211.2 V`, EPS `210.5 V`, with grid import
`11.127 kW`.

Interpretation: the service/site voltage sag is genuine and visible at several
independent points. The car's `196 V` is approximately another 15 V below the
Fox measurement, consistent with additional downstream/charging-circuit drop.

## 11:30 stop sequence

Before Force Charge, at 11:29:28–11:29:34:

- car: `15 A / 3 kW`, reported voltage `209 V`;
- Fox grid voltage: approximately `231.0 V`;
- Fox EPS voltage: `230.5 V`;
- grid import: `0.010 kW`;
- home load: `7.063 kW`;
- battery was discharging approximately `5.663 kW`;
- PV: `1.390 kW`;
- Fox mode: `Self Use`.

The roughly 22 V difference between Fox and the car existed before the
whole-site sag, which is evidence of a downstream EV branch/connection drop.

At 11:30:00 Fox switched to `Force Charge`. The battery changed from supporting
the house to charging at approximately `10.85 kW`.

At 11:30:21 TeslaMate recorded the car dropping to `0 A / 0 kW`.

At 11:30:28:

- Fox grid voltage: `214.1 V`;
- Fox EPS voltage: `213.4 V`;
- grid import: `12.583 kW`;
- battery charging: `10.850 kW`;
- home load: `7.225 kW`;
- PV: `1.702 kW`.

At 11:30:58 grid import peaked at `12.726 kW`; Fox voltage was still only
`215.9 V`.

Interpretation: the timing strongly supports the Tesla stop being caused by the
extra site-wide sag when Force Charge was applied on top of the EV/house load.

## 14:06 cable-reseat control case

Around 14:05:59:

- car resumed at `15 A / 3 kW`;
- Fox grid voltage: `233.5 V`;
- Fox EPS voltage: `233.0 V`;
- grid import: approximately `0 kW`;
- Fox mode: `Self Use`.

The vehicle touchscreen showed approximately `211 V` under load. Fox and the
vehicle values are not perfectly synchronized—the Fleet voltage sensor updated
later—but the same-minute difference is consistent with a substantial
downstream charging-circuit drop even without high site import.

## Brain4 10 kW cap finding

The configured `input_number.brain4_max_grid_draw_kw` is `10.0 kW`, but
Recorder measured `11.288 kW` and `12.726 kW` during these incidents.

The apply logic calculates Force Charge headroom from current grid draw and
current configured charge power. Immediately before Force Charge, the home/EV
load was being offset by battery discharge, so grid draw was near zero. When
the mode flipped, the battery both stopped supporting that load and began
charging; the total service draw therefore exceeded the intended 10 kW cap.

The inverter's own configured import limit is `14.5 kW`, so it did not enforce
the lower Brain4 limit.

This is a coordination/control-model defect, not evidence that the 10 kW cap
itself is enforced physically.

## Conclusions

1. Tesla's voltage-drop warnings align with FoxESS Recorder data.
2. High concurrent battery charging plus EV/house load caused a whole-site
   voltage sag.
3. The EV charging path also appears to have substantial additional downstream
   voltage drop.
4. Both issues can be true simultaneously and compound each other.
5. Brain4's present 10 kW calculation is not a reliable whole-site hard cap.

## Safest follow-up

- Electrical: have the EVSE/outlet, plug, terminations and EV branch circuit
  inspected under load.
- Control: before another overlap test, add a read-only guard/analysis for
  Fox voltage, total grid import and measured EV current.
- Future actuation: dynamically reduce EV amperage and/or battery Force Charge
  so measured grid import remains below a conservative limit; do not calculate
  headroom solely from pre-transition grid draw.

