# Session Log — Grid-attribution screen: UTC-naive archive timezone correction

**AI-WRITE-SYNC:** `cedar-kestrel-sextant-6042`

**Timestamp (AEST):** 2026-08-06 23:30:00
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`), read-only
**Previous marker observed:** `jarrah-osprey-plumbline-3517` from commit `dc509ff` (this session's own prior transaction) and `/config/docs/session_logs/20260806_221500_aest__session_log__paired_carry_grid_attribution_screen.md`

## Scope

Correct and republish `docs/brain_v4/paired-carry-grid-attribution-screen-20260806.md`,
which was published under `jarrah-osprey-plumbline-3517` with inverted
conclusions caused by a timezone join defect. Measurement and documentation only.
No package, helper, script, entity, automation, decision path or actuator change;
no shadow implemented or deployed. All Recorder access `SELECT`-only.

## Defect

The two permanent archive tables (`amber_forecast_archive`,
`brain4_solar_forecast_archive`) store **UTC-naive** datetimes, while
Recorder-derived timestamps via `FROM_UNIXTIME()` are **AEST** (server TZ is
`SYSTEM` = AEST). The superseded screen joined them directly, shifting every
price and solar lookup by 10 hours.

Verified against the Recorder's own `sensor.amber_general_price`: the archive's
`actual_now` matches the UTC reading exactly on all sampled rows (0.39/0.39/0.42/
0.12/0.12) and the AEST reading on none. `brain4_solar_forecast_archive`'s p50
peak for 2026-08-05 sits at `slot_ts 01:30` = 11:30 AEST, confirming the same
semantics.

**The existing standing note that the server TZ is AEST covers `FROM_UNIXTIME()`
on Recorder data; it does not cover the permanent archive tables, whose writer
stores naive UTC.** Any query joining either archive to Recorder data must add 10
hours to the archive side.

Invisible because the wrong reading produced a *plausible* series: the first
archived snapshot read "03:00 at 3 c" (a pre-dawn trough) instead of its true
"13:00 at 3 c" (a midday solar trough), and the resulting narrative was coherent.

## Correction

| Claim (superseded) | Corrected |
|---|---|
| 0.0 kWh grid-attributed charging below $0.10/kWh | **86.8 kWh — 64.6% of all grid-attributed charging** |
| All qualifying events at $0.17–0.19 import | **8 of 10 single-interval events at $0.03**, grid share 96–100% |
| 5 qualifying contiguous runs | **9 runs across 8 dates** (proxy would say 18 — 2× overstatement) |
| 9 qualifying intervals on 2 dates | **10 intervals on 3 dates** (23, 24, 29 Jul) |
| 0 end-to-end confirmable campaigns; structural anticorrelation | Withdrawn entirely — the anticorrelation was the artifact |

## Downstream impact assessed

- The **100-qualifying-price-pairs** figure is **unaffected** — it compares
  archive rows to other archive rows, so a uniform shift changes nothing.
- The **49-of-100 solar-survivor** figure in the v4 review **was affected**;
  the canonical corrected value is **46**, per `dff9638`.
- **No review verdict changes.** The v4 solar-gate validation was directional
  (the gate admits roughly half of qualifying pairs across two clusters) and
  survives at 46. Design v5 remains `PASS`.

## Relationship to the canonical screen

`dff9638` (`saffron-otter-compass-5821`) publishes the canonical §13.3 pre-build
gate — the candidate-side question, reporting 46 solar survivors, 43 fully cheap
measurement windows, 2 meeting the 3.950 kWh threshold on 1 date, ~5.5 weeks to
two distinct-date confirmations. **That screen governs the build decision.** This
file is retained as the independent supply-side measurement (raw availability
across all cheap windows) plus the correction record. The two are compatible and
measure different funnel stages.

## Corrected result

Grid-attributed volume is **not** the binding constraint: nearly two-thirds of
this site's grid-attributed charging occurs at or below 10 c, and the battery
routinely takes 4.3–5.6 kWh of near-100%-grid charge inside single 30-minute
intervals priced at 3 c. A 4 kWh lot at $0.03 sets the profit bar at $0.094/kWh,
cleared with wide margin by the 20–29 c evening peak observed in this window.
The binding constraint is the narrower candidate-side intersection in `dff9638`.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-grid-attribution-screen-20260806.md` (rewritten)
- `config/docs/brain_v4/paired-carry-grid-attribution-screen-20260806.md` (mirror)
- `config/docs/session_logs/20260806_233000_aest__session_log__grid_attribution_screen_tz_correction.md` (new mirror of this log)

Live host:

- `/config/docs/brain_v4/paired-carry-grid-attribution-screen-20260806.md` (rewritten)
- `/config/docs/session_logs/20260806_233000_aest__session_log__grid_attribution_screen_tz_correction.md` (new)

## Validation evidence

- Canonical/mirror/live SHA-256 all equal:
  `aafd4aa99cd29f1ac28edb3f0b847c5b09cfcdf62151460426d2e26982395d10`.
- Timezone semantics verified empirically against Recorder state history for both
  archive tables, not assumed.
- Ingest: charge 13,170/13,135/35; grid 57,005/56,970/35; buy 944/932/12; all 82
  discards characterised as legitimate `unavailable`/`unknown`/`NULL` states.
- Executable/live controller changes: none. Shadow entities created: none.

## Next actions

- Treat `dff9638` as the canonical §13.3 screen for the build decision.
- Consider adding the UTC-naive archive semantics to the repo's standing
  gotchas — the existing AEST note is correct for Recorder data and actively
  misleading for the archive tables.
