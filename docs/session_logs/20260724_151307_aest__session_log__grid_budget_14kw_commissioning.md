# Session log — 14 kW grid-budget commissioning

**Date:** 2026-07-24 15:13 AEST  
**Scope:** Confirm the physical grid-supply context, raise Brain4's software
site budget from 10.0 kW to 14.0 kW, and preserve the existing safety margin.

## Evidence

User-supplied switchboard and inverter photographs establish:

- the labelled `MAIN SWITCH (GRID SUPPLY)` is a Hager `C63`;
- the installation is single-phase;
- the Fox KH9.9 Australian nameplate specifies a 63 A / 14.5 kVA maximum AC
  input; and
- the Nader 80 A device is on the battery DC circuit and is not a grid-import
  constraint.

At 230 V, 63 A is approximately 14.5 kVA. This is the physical context for the
software budget, not evidence that Home Assistant provides a hard electrical
cutoff.

## Change

- `input_number.brain4_max_grid_draw_kw`: `10.0` → `14.0 kW`
- persistent package initial value: `10.0` → `14.0 kW`
- `input_number.brain4_grid_cap_margin_kw`: unchanged at `1.0 kW`

The current apply formula therefore normally offers at most approximately
13.0 kW of battery-aware site headroom:

```text
headroom_kw = max_grid_draw_kw - site_base_kw - grid_cap_margin_kw
```

## Pre-change live state

- grid draw: `0.033 kW`;
- effective desired mode: `Self Use`;
- Fox work mode: `Self Use`;
- EV drawing power: `off`; and
- grid-cap margin: `1.0 kW`.

This was an idle, low-load commissioning point. No force-charge session was
manufactured.

## Safety interpretation

The 14 kW helper is a coordination budget. It does not replace the C63 breaker,
the inverter's internal protection, branch protection, or licensed electrical
assessment. Because the apply path retains a 1 kW margin, its nominal target is
about 13 kW rather than the 14 kW hardware-adjacent value. Continue observing
the next natural overlapping EV and house-battery charge session for grid
import, voltage, and cap diagnostics.

## Post-change verification

- Home Assistant configuration check: valid;
- live `input_number.brain4_max_grid_draw_kw`: `14.0 kW`;
- persistent package `initial`: `14.0 kW`; and
- no input-number reload or Home Assistant restart was required.

## Upcoming dedicated 32 A EV circuit

The current EV software is intentionally not yet configured for 32 A:

- the promoted EV control law clamps its target to 12 A;
- `sensor.ev_effective_charge_current` independently clamps to 12 A;
- automation `1778531474733` independently clamps its write to 12 A;
- the shared-laundry interlock still applies 12/6/0 A limits; and
- while the car is away, `number.eva_charge_current` currently advertises a
  runtime maximum of 16 A.

Keep those constraints until the electrician has commissioned the dedicated
circuit and EVSE. At cutover, verify the plugged-in runtime maximum, replace the
three coordinated clamps through a single commissioned maximum helper, retire
the obsolete laundry-circuit gate, and add or verify whole-site arbitration
before allowing unattended 32 A charging. The first charge should be a staged,
supervised canary rather than an immediate full-current session.
