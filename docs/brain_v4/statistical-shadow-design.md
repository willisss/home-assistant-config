# Brain4 Statistical Shadows

**Status:** live observation only from 2026-07-21; no decision or actuation
consumer. The live Home Assistant host remains the source of truth.

## Purpose and boundary

Brain4 already has deterministic current-price and forecast rules. These shadows
add uncertainty estimates without enlarging the live decision template:

- `brain4_load_distribution.py` estimates a distribution of energy demand rather
  than one daily-use number.
- `brain4_price_likelihood.py` estimates the chance that a useful buy or sell
  opportunity appears in the next 24 hours.
- `brain4_statistical_shadows.yaml` publishes both models and one compact outlook.

They are sibling analytical functions, not branches inside the "mega brain".
That separation is intentional: model failure becomes `unknown`/`degraded` and
cannot affect `select.fox_work_mode`, EV current, or any safety gate.

## Entities

| Entity | State | Important attributes |
|---|---|---|
| `sensor.brain4_load_distribution_shadow` | upcoming-night P90 kWh | P10/P50/P90 window and daily kWh, samples, effective samples, weather match, confidence |
| `sensor.brain4_price_likelihood_shadow` | probability (%) of clearing the current profitable-sell bar in 24h | cheap-buy probability, historical probabilities, calibrated forecast view, archive age/depth, confidence |
| `sensor.brain4_statistical_outlook_shadow` | `degraded`, `low_confidence`, `building`, or `observing` | compact presentation of both models; `feeds_brain4_decisions: false` |

The package contains no automation, action or shell command. Its two
`command_line` sensors only execute SELECT-only scripts.

## Load distribution

Source: hourly long-term statistics for native `sensor.fox_load_power`, currently
available from December 2025. Each historical sample integrates the same real
night window used by Phase B. A window crossing midnight advances into the next
calendar date; a regression test locks this down.

Each day is weighted by:

1. recency, with a 90-day half-life;
2. circular day-of-year proximity, so December and January remain adjacent;
3. weekday versus weekend;
4. a deliberately light match to recent `weather.moorooka` temperature and
   condition history.

The output includes P10/P50/P90 and effective sample size. Local weather has
only about Recorder-retention depth, so it may adjust a sample but cannot confer
high confidence by itself.

### EV limitation

`fox_load_power` is whole-site load and therefore includes EV charging. The
older Fleet `eva_charger_power` history is not accepted as physical truth after
the stale-state failures documented in the runbook; reliable TeslaMate history
only began on 2026-07-17. The shadow declares
`load_scope: whole-site-including-ev` and `ev_separation:
not-applied-fleet-history-not-physical-truth`.

This makes the upper tail a useful observed whole-site risk distribution, but it
must not later be combined with a separate EV reserve without first developing
and validating an EV-excluded series. P50 is less sensitive to intermittent EV
sessions; P90 is intentionally not presented as "house-only."

## Price likelihood

Sources:

- hourly long-term statistics for actual Amber buy and feed-in prices;
- the latest curve in the permanent `amber_forecast_archive` table;
- `sensor.brain4_required_profitable_sell_price` as the current dynamic sell
  threshold (15c fallback only if that sensor is invalid).

Historical 24-hour windows are weighted by recency (120-day half-life), circular
season proximity, and weekday/weekend type. The model reports direct event
probabilities such as at least one buy slot at or below 10c and at least one sell
slot above the live profitable-sell threshold.

The latest Amber forecast is calibrated by joining older predictions to later
near-slot actual observations captured in the archive. Residuals are separated
into 0–2h, 2–6h, 6–12h, and 12h+ horizon buckets. Forecast influence is capped
at 80% and starts near 25%; it rises with distinct calibration days, not with
the much larger number of correlated five-minute rows. Confidence remains
`building` until the archive has at least 14 distinct days.

Local weather is not independently weighted in the price model. Amber's market
forecast already reflects expected demand, renewable generation and weather;
adding Moorooka weather again would double-count a weak local proxy. Season is
still applied to the independent historical baseline. Weather belongs directly
in the load model. The sibling solar-generation uncertainty model is now live
as an isolated shadow; see `solar-sufficiency-shadow-design.md`.

## First live pre-deployment run (2026-07-21 15:42 AEST)

The scripts were executed from stdin inside the HA core container before any
file was installed:

- load: 204 sample days / 81.0 effective days / 30 weather-matched days;
  upcoming-night P10/P50/P90 = 8.471/10.043/18.500 kWh; confidence `medium`;
- price: 234 sample days / 100.5 effective days / 4 archive-calibration days;
  chance of a <=10c buy slot = 86.9%; chance of clearing the live 15.34c sell
  bar = 12.1%; confidence `building`;
- latest forecast in that run: 6.0c minimum buy and 12.0c maximum sell, so the
  low near-term sell likelihood is directionally consistent with the curve.

These are observations, not commands or cutover evidence.

At the 2026-07-23 EV reserve-recovery audit the price model had advanced to
6 calibration days, but confidence remained `building`; the unified scorecard
had only 2 completed price outcomes. Its 88.8% <=10c result described **at least
one** qualifying interval in the next 24 hours. It did not answer whether four
to five hours of recovery energy would fit between 21:00 and 06:00. The future
EV shadow may reuse the model's archive/calibration pattern, but not that
headline probability as a charge gate. See
`ev-reserve-recovery-shadow-design.md`.

## Isolation and verification

```bash
grep -R -n -E \
  "brain4_(load_distribution|price_likelihood|statistical_outlook)_shadow" \
  /config/automations.yaml /config/packages/*.yaml /config/scripts/*.py \
  | grep -vE \
    'brain4_statistical_shadows|brain4_solar_sufficiency_shadow|brain4_shadow_scorecard'
```

Expected: no output. The allow-list is intentional: the isolated
solar-sufficiency engine consumes the load distribution and the isolated
scorecard reads load/price health. The older package-only grep is no longer a
valid zero-output test. Also inspect both Python files for SQL mutation verbs
and HA service/token paths; neither is permitted.

Tests:

```bash
python3 -m unittest \
  docs/brain_v4/Ground-Up-Model/tests/test_brain4_statistical_shadows.py
```

## Promotion gate

No automatic promotion is planned. Before any consumer is proposed:

1. collect at least 30 distinct forecast-calibration days and span more than one
   price/weather regime;
2. score predicted probabilities with calibration tables or Brier score, not
   anecdotes;
3. validate load quantiles by observed coverage (roughly 10% below P10 and 10%
   above P90), using native energy/SoC physical truth;
4. build a trustworthy EV-excluded load series before combining P90 with a
   separate EV reservation;
5. replay the proposed decision use, document the value and failure direction,
   then seek explicit cutover approval.

The solar sufficiency layer consumes the load distribution but remains a
separate function. It retains the whole-site/EV limitation and must not add a
second EV reserve. See `docs/brain_v4/solar-sufficiency-shadow-design.md` for
that interface and its independent promotion gate.
