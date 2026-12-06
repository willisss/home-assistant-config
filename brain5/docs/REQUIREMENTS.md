# Brain v5 requirements

Status: **shadow design baseline frozen under delegated authority, 2026-11-13**.
Live control, cutover and cleanup are not authorised.
Delivery: [Story 459](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/459).

Rich subsequently requested autonomous full design and independent shadow
implementation/installation. That instruction supersedes the drafting-only
approval and separate-AI handoff gates below. Routine choices are resolved in
[DESIGN.md](DESIGN.md); this earlier draft is retained as the requirements
provenance. Its remaining-decision table and approval sequence are historical
for the drafting stage, not blockers on the authorised shadow work.
Updated: 2026-11-13 AEST.
Owner: Rich. Feature: [448](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/448).
Drafting task: [458](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/458).

This is the starting specification for a successor to Brain4. It records the
choices agreed so far and identifies the decisions still needed before a
historical evidence package or controller design can be commissioned. There is
no Brain v5 package, entity, actuator consumer or deployment in this change.

## Agreed operator requirements

The initial choices below come from Feature 448. The baseline, reserve and
initial EV-policy choices were confirmed by Rich on 13 November 2026.

| ID | Requirement | Status/source |
| --- | --- | --- |
| R01 | Minimise net energy spend in dollars: import charges and applicable fees less export income. Choose solar self-use, storage or export by its best net monetary value. | Agreed in Feature 448 |
| R02 | Allow grid charging and battery export when economically useful and within operating limits. | Agreed in Feature 448 |
| R03 | Include EV charging in site coordination. A separate EV guard retains ownership of charging; the battery controller must not become a second charger writer. | Agreed in Feature 448 |
| R04 | Autonomous control requires explicit arming. Preserve single-writer ownership and fail-closed behaviour. | Agreed in Feature 448 and workspace safety contract |
| R05 | Battery wear is not a limiting optimisation objective. Hardware, electrical, reserve and equipment protection limits remain mandatory. | Agreed in Feature 448 |
| R06 | Measure savings against a solar/battery self-consumption baseline with the same household load and EV charging needs. | Rich, 2026-11-13 |
| R07 | Preserve a 10% house-battery SoC reserve during normal arbitrage. A stricter equipment or safety floor takes precedence. | Rich, 2026-11-13 |
| R08 | Keep the current EV policy initially. This does not approve a new EV target, departure deadline, reserve-recovery policy or current limit. | Rich, 2026-11-13 |

These individual agreements do not approve the complete requirements document,
the input/output contract, implementation, deployment or device operation.

## Monetary objective and comparison baseline

For an evaluation window, use normalised prices in AUD/kWh:

`net spend = sum(import kWh × import price) - sum(export kWh × export credit)
             + applicable fixed fees - applicable bill credits`

`arbitrage benefit = baseline net spend - v5 net spend`

Positive export credit means revenue; a negative export credit means a charge.
Negative import prices are valid. Count each cashflow once. Solar has an
opportunity value, not a second fictitious purchase cost or revenue. Do not
subtract a battery ledger acquisition cost again from cashflow already charged
when the grid energy was imported.

The following baseline mechanics are **proposed for review**, rather than
additional operator approvals:

- Solar serves site demand, then charges the house battery within its limits;
  remaining surplus is exported or curtailed under the same export constraints.
- The house battery serves demand above the agreed reserve. There is no
  deliberate grid-to-house-battery charging or battery-to-grid export in this
  baseline. Grid imports meet the remaining demand.
- Both runs use the same weather, household demand, EV availability and service
  requirement, starting asset energy, equipment limits and comparable terminal
  asset energy. Do not claim savings by ending with a depleted house battery or
  undercharging the EV. The terminal-energy and unmet-service comparison method
  must be approved before replay.
- Keep the current EV policy in both runs initially. Because that policy can
  react to battery mode and site conditions, matching its code alone does not
  prove equal service. Define and check equivalent EV service before scoring.
- Show bill totals and controllable energy savings separately. Identical fixed
  fees cancel in the benefit comparison. The recorded $10/month Amber credit
  ending after October is a bill change, not v5 trading performance.

## Recorded Amber/Energex 96200 pricing context

The operator selected the Amber change already recorded in October/November,
not a new offer. The source is the [verified tariff record](../amber-api.md)
and the November 3 session logs linked there. This is existing context; it is
not a newly collected or approved v5 historical evidence package.

| Treatment | Brisbane local window, every day | Recorded component |
| --- | --- | ---: |
| Summer export reward, November–March | 17:00–20:00 | +12.20 c/kWh |
| Non-summer export charge, April–October | 11:00–13:00 | -2.21 c/kWh |
| Summer import peak, November–March | 17:00–20:00 | 19.53 c/kWh network component |
| Import off-peak, all year | 09:00–15:00 | 0.43 c/kWh network component |

These are network components, not the total tradable prices. Import shoulder,
fixed fees and the full schedule remain in the source record.

The proposed pricing contract is:

1. Use total applicable interval import and export prices. Verify the source's
   included tariff components and convert units/sign exactly once.
2. Do not add 12.20 c/kWh to, or subtract 2.21 c/kWh from, a total Amber price
   that already includes that adjustment. Do not infer that inclusion from the
   calendar alone. Record the source and verification date in the later evidence.
3. Treat summer evening exports as opportunities to evaluate, not an instruction
   to empty the battery. Include the cost and feasibility of later household
   supply, losses, the reserve and EV/site constraints.
4. Evaluate non-summer midday export using the total price. A negative network
   component does not by itself make the total export credit negative.
5. Use explicit interval starts/ends and actual duration in Brisbane time.
   Do not use Amber `nem_date` as an interval start or assume every slot is
   30 minutes. Exact boundaries, missing coverage and overlaps need a tested
   contract before evidence collection.

## Operating and ownership boundaries

- The 10% reserve constrains normal economic dispatch. Its measured-SoC source,
  tolerance and any outage/emergency exception remain to be specified; an
  unanswered question grants no exception.
- Grid import, battery charge/discharge and export must satisfy commissioned
  site and equipment limits. Historic helper values are not approval of v5
  limits; verify their current authority during contract preparation.
- Retain the current EV policy and its independent clamp, source health,
  laundry/circuit safeguards and runtime hardware current ceiling. Map every
  dependency on Brain4 mode/price/context before proposing a v5 interface.
- Preserve exactly one owner per physical output. Brain4 remains the current
  inverter owner. Any future v5 takeover needs a separate implementation and
  cutover record proving there is no overlap or uncontrolled force mode.
- Preserve the documented stale-data safety return and EV fail-closed rules.
  Proposed v5 degradation behaviour and explicit arm/disarm semantics must be
  reviewed; do not equate suppressing writes with returning an active force
  mode to safety.
- The initial v5 work is requirements and a contract. Any later observer must
  have no actuator consumer. Neither this draft nor an observer approves live
  actuation.

## Decisions still required

| Decision | Current state | Required resolution |
| --- | --- | --- |
| Baseline dispatch and terminal-energy treatment | Self-consumption baseline chosen; mechanics above are proposed | Approve comparable end energy and EV-service treatment |
| House battery upper SoC and usable capacity | TBD | Distinguish the trading target, hard limit and calibrated usable energy |
| Reserve measurement and exceptions | 10% chosen; details TBD | Define tolerance, hardware-floor precedence and outage/manual policy |
| Site and equipment operating envelope | TBD | Verify import/export limits, power/ramp limits and coordination margin |
| Current EV-policy compatibility | Preserve policy chosen; dependency inventory pending | Freeze its contract and define priority/headroom sharing |
| Forecast uncertainty and missing inputs | TBD | Approve source freshness, forecast coverage and permitted fallback behaviour |
| Arm, disarm, restart and manual override | Explicit arming agreed; exact transitions TBD | Define safe entry/exit, restored state and stale-plan rejection |
| Planning horizon and decision timing | TBD | Specify delivery intervals, forecast reach and replan/expiry timing |
| Evidence period and promotion bar | TBD | Define seasonal coverage, comparison metrics and later shadow/soak criteria |

## Approval and next stages

1. Rich reviews this requirements baseline and resolves the remaining policy
   choices. Approved choices must be recorded explicitly, not inferred from
   the existence of this document or a closed drafting task.
2. Complete and obtain operator approval of the
   [input/output contract](INPUT_OUTPUT_CONTRACT.md), including exact sources,
   freshness thresholds, limits, ownership and degradation behaviour.
3. Only after both approvals, collect a provenance-preserving historical
   evidence package. Keep actual settlement data separate from forecasts
   available at decision time and identify gaps or historical tariff mismatch.
4. Prepare the self-contained handoff requested by Feature 448. It is design
   input only and confers no implementation, deployment or device authority.

Feature 448 remains open. Production implementation and any physical acceptance
test require their own scoped work, safety review and current authorisation.
