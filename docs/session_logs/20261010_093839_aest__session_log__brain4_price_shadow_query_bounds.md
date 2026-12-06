# Brain4 price-shadow query bounds — session log

- **Timestamp:** 2026-10-10 09:38:39 AEST
- **AI-WRITE-SYNC:** `cobalt-nimbus-quartz-6419`
- **Host/context:** Home Assistant workspace and live HA host; Azure Boards Work Item 431.
- **Scope:** Restore the observation-only Brain4 price-likelihood shadow after its archive queries exceeded the command-line sensor timeout.

## Baseline

- `sensor.brain4_price_likelihood_shadow` had been `unknown` since 5 October.
- The unified shadow scorecard was `degraded` only because its `price` component was unhealthy.
- A bounded live diagnostic showed the producer did not complete within the command-line sensor's 90-second allowance. Query-phase profiling isolated the delay to `calibration_residuals`; historical actuals completed in 2.13 seconds and the latest-forecast lookup in 0.01 seconds.
- This producer and scorecard are SELECT-only observers with no Brain4, inverter, EV, helper, or actuator consumer.

## Change

- Bounded latest-forecast snapshot selection to the useful 48-hour freshness window.
- Bounded calibration on both archive-query sides to 30 days, the point at which `blend_probability` already caps forecast weighting.
- Selected the near-current forecast row per archive snapshot before grouping; the archiver writes the same `actual_now` value to every row in a snapshot.
- Added regression checks for both archive bounds and the active-price-row filter.

## Files touched

- Local + live: `config/scripts/brain4_price_likelihood.py`
- Local: `docs/brain_v4/Ground-Up-Model/tests/test_brain4_statistical_shadows.py`
- Local + live mirror: this session log.
- Live rollback copy: `/config/scripts/brain4_price_likelihood.py.bak_pre_20261010_0929`.

## Validation

- Local statistical-shadow tests: **PASS** — 11 tests.
- Python compilation and `git diff --check`: **PASS**.
- Live `check_config`: **valid**.
- Direct live producer execution: **PASS** in 23.4 seconds; valid JSON, fresh forecast, 30 calibration days, `confidence: high`, and `error: null`.
- Targeted command-line reload: **PASS**.
- Live post-reload state: `sensor.brain4_price_likelihood_shadow = 89.4`, high confidence, no error.
- Live post-reload scorecard: `building`, 8/8 healthy components, no unhealthy components or attention reasons. Remaining maturity blockers are expected ranked/EV evidence gates.

## Outcome

**PASS** — price-shadow observability recovered without changing any physical control path.

## Next actions

1. Allow normal 30-minute price-shadow scans to confirm the query remains comfortably within timeout as the archive grows.
2. Retain the existing scorecard maturity blockers until their separate ranked and EV evidence gates are satisfied.
