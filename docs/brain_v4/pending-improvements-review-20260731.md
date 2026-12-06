# Brain4 and Home Assistant Pending Improvements Review

**Reviewed:** 2026-07-31 14:44 AEST
**AI-WRITE-SYNC:** `opal-kookaburra-river-5724`
**Outcome:** `PASS_WITH_NOTES` — the live controller is healthy, but the pending
decision-path upgrades are not yet ready for promotion.

## Executive decision

Keep Brain4 live in its current form. Do not promote Step 6a, ranked BUY Step
6b, EV reserve recovery, or self-fund SELL to live control yet.

The widened Step 6a replay closes the design's largest evidence gap: the new
current-interval refill semantics did not change bridge status, arbitrage
eligibility, EV protection, or sell-floor eligibility in the post-Step-3
sample. Step 6a is therefore **conditionally approvable after two fail-closed
defects are corrected and re-tested**:

1. forecast/input freshness must be part of validity, not merely an attribute;
2. partial or conflicting interval overlaps must be detected and fail closed.

The surrounding platform has one operational stop sign before any planned
restart or cutover: automatic backup failure is an ignored repair. Restore and
prove backup/recovery first.

## Scope and evidence

This was a read-only review of:

- live Home Assistant posture, entities, repairs, updates, logs and a recent
  Brain4 apply trace;
- active and pending Brain4 packages, Python engines, tests and design notes;
- Recorder data from 2026-07-24 00:00 through 2026-07-31 14:30 AEST;
- repository/documentation health and current Git state.

No Home Assistant entity, helper, automation, dashboard, integration, update,
or actuator was changed.

### Live posture

- Home Assistant OS 18.1, Supervisor 2026.07.5 and Core 2026.7.3.
- Brain4 controller armed, shadow mode off, manual override `Auto`.
- Operational data fresh; zero Brain4 errors today.
- Brain4 remains the sole work-mode writer.
- A recent apply trace completed normally and changed `Self Use` to
  `Feed-in First` with valid grid-cap inputs, 14.0 kW site budget, 1.0 kW
  margin, 14.087 kW calculated headroom and no cap hazard.

## Step 6a widened replay

The replay reconstructed the pending minute-weighted replacement price and its
downstream bridge/economic effects at one actual forecast update per 30-minute
bucket.

| Evidence | Result |
|---|---:|
| Samples | 365 |
| Coverage failures | 0 |
| Current interval selected as refill | 252 (69.0%) |
| Bridge status changes | 0 |
| Arbitrage gate changes | 0 |
| EV-protect gate changes | 0 |
| Sell-floor eligibility changes | 0 |
| Replacement-risk changes | 1 (`false` → `true`) |
| Observed `BRIDGE_SHORT` Force Charge samples lost | 0 |

Important distribution changes:

- replacement price median delta: +$0.0003/kWh;
- replacement price p05/p95: -$0.0282 / +$0.0837 per kWh;
- bridge-required median delta: -0.15 kWh, minimum -3.01 kWh;
- bridge gap median delta: -0.04 kWh, range -1.11 to +0.20 kWh;
- sell-floor median delta: 0 percentage points.

This closes the widened-bridge evidence request in
`step6a-replacement-minute-weighted-design.md` §9 for the stable post-Step-3
period. It is not a full seasonal proof: the sample contains almost entirely
`SURPLUS` bridge states and no natural `BRIDGE_SHORT` charging episode.

## Findings and required actions

### P0 — restore automatic backups before planned change

Home Assistant contains an ignored `backup.automatic_backup_failed` repair from
March 2026. A config check is currently valid, but that is not a recovery path.

Required acceptance evidence:

1. un-ignore and diagnose the repair;
2. complete a fresh automatic backup;
3. verify the backup is listed, readable and stored at the intended target;
4. only then schedule Core/firmware updates or Brain4 cutover.

### P1 — Step 6a does not yet fail closed on stale inputs

The Jinja shadow checks temporal coverage but does not require the Amber
forecast to be fresh. The project's forecast freshness sensor is deliberately
non-blocking and is not consumed here. A stale but populated forecast array can
therefore keep `coverage_ok=true`.

The Python reference has the same semantic weakness in a different form:
`latest()` skips `unknown`/`unavailable` rows and can select an indefinitely old
last-good value. It publishes `forecast_age_s`, but does not gate status or
availability on it. Its payload timestamp proves the process ran, not that its
inputs were current.

The Jinja shadow also supplies valid-looking defaults for unavailable policy
helpers. That hides input failure in a decision-critical path.

Required fix:

- add explicit `inputs_valid` and `forecast_fresh` outputs;
- use the actual source update timestamp and a documented maximum age;
- make `coverage_ok` require coverage, fresh forecast/current price and valid
  numeric knobs;
- make every prospective consumer require the combined validity flag;
- add stale-forecast, unavailable-price and unavailable-helper tests.

Relevant code:

- `config/packages/brain4_replacement_v4_shadow.yaml` lines 61–67 and 166–180;
- `config/scripts/brain4_replacement_shadow.py` lines 53–68 and 177–193.

### P1 — partial overlaps are silently assigned an arbitrary price

The union sweep makes duplicate minutes count only once, which protects
coverage. However, the earlier sorted interval silently owns overlap minutes.
`slots_overlapping` increments only when the later interval contributes no new
minutes; partial overlaps are not surfaced. If overlapping intervals carry
different prices, price selection is therefore arbitrary and the replay's
reported zero overlaps can miss partial overlap.

Required fix:

- detect any overlap minutes, including partial overlaps;
- distinguish identical duplicates from conflicting prices;
- fail closed on conflicting overlaps, or document and test an authoritative
  precedence rule;
- report overlap minutes and conflicts, not only fully shadowed slot count.

Relevant code:

- `config/scripts/brain4_replacement_engine.py` lines 202–226;
- `config/packages/brain4_replacement_v4_shadow.yaml` lines 152–175.

### P1 — self-fund SELL shadow overstates the economic claim

The current plan uses gross export revenue to offset today's net grid cost.
Despite the header, it does not subtract tranche acquisition cost, round-trip
loss, battery friction, or any replacement-cost policy from each proposed sale.
It therefore answers “can gross sale revenue equal today's bill?”, not “can
profitable spare-energy sales self-fund today's grid cost?”

Its use of current-price `sellable_kwh_now` for future scheduled slots is not
always conservative. A low current price can create false negatives; a high
current price followed by lower future prices can overstate future profitable
capacity. The state `no_window_left` also conflates no safe capacity, no ranked
window and invalid inputs.

Required fix before any promotion:

- compute per-slot, per-tranche net contribution;
- include tranche cost, efficiency and friction explicitly;
- recompute sellable tranche capacity at each future slot price;
- expose `inputs_invalid`, `no_safe_capacity`, `no_ranked_sell_window` and
  `uneconomic` separately;
- test falling-price, rising-cost-basis and unavailable-input cases.

Relevant code: `config/packages/brain4_self_fund_shadow.yaml` lines 14–23 and
43–84.

### P1 — EV reserve-recovery evidence is externally blocked

The recovery shadow is live but currently invalid. Tesla Fleet reports an
unauthorized-scope error; the scorecard also reports no natural recovery
episode, a missing departure contract and source coordination not ready.

Required sequence:

1. repair Tesla Fleet authorization/scopes;
2. define the departure/deadline contract;
3. establish source-of-truth coordination;
4. observe at least one natural recovery episode;
5. only then consider a live consumer.

### P2 — documentation contract currently fails

`python3 config/scripts/brain4_documentation_audit.py` fails:

- both helper inventories omit
  `input_datetime.brain4_last_restart` and
  `input_number.brain4_errors_today`;
- both generated interface appendices are stale;
- active helper count is 63 while the docs still describe 61.

There is also status drift: `START_HERE.md` still labels the Phase B overnight
model as shadow in one table even though it was promoted on 2026-07-24, and
older open-item text still says to build an EV recovery shadow that already
exists.

Required action: update curated descriptions, run the audit's generated
appendix refresh deliberately, review the diff in both doc trees, and require a
clean audit before any Brain4 cutover commit.

### P2 — platform error noise is obscuring real failures

- Ecovacs authentication errors repeat heavily and account for many restored
  stale entities.
- Tesla Fleet authorization errors are directly relevant to EV work.
- Shelly RPC noise and Adaptive Lighting coroutine warnings remain.
- Watchman is scanning backup copies, producing large false-positive warning
  volume for missing automation IDs.

Recommended action: fix/re-auth Ecovacs and Tesla Fleet, exclude backup
directories from Watchman, then reassess Shelly and Adaptive Lighting with a
cleaner log baseline. Do not bulk-delete the 87 restored registry candidates
until consumers and config entries have been checked.

## Pending update disposition

| Update | Recommendation |
|---|---|
| Core 2026.7.3 → 2026.7.4 | Low-risk patch; no reported breaking changes affecting installed integrations. Apply only after backup proof, then re-run config check, Brain4 posture and apply-trace verification. |
| Two Zigbee firmware updates, 33574183 → 33576193 | Identify the physical devices and vendor notes first. Update one at a time after backup, then verify availability, controls and Zigbee mesh stability. |
| meross_lan v5.7.1 → v5.8.0 (skipped) | Leave skipped unless the site uses affected MTS300/EM06 functions or needs its fixes. It requires a manual Home Assistant restart, so bundle only with a controlled maintenance window. |

## Recommended order of work

1. Repair and prove automatic backups.
2. Repair Tesla Fleet authorization; reduce Ecovacs/Watchman log noise.
3. Correct Step 6a freshness/input and overlap semantics; extend tests.
4. Refresh helper/interface docs and make the documentation audit pass.
5. Re-run the widened replay, including a future natural `BRIDGE_SHORT`
   episode if available.
6. Promote Step 6a under the existing `Self Use` → `Hold` maintenance protocol,
   with a rollback-ready backup and post-cutover trace verification.
7. Start the Step 6b soak clock again only after the Step 6a cutover is stable.
8. Redesign self-fund SELL economics before treating it as more than a
   diagnostic shadow.

## Validation performed

- live Home Assistant configuration check: valid;
- replacement engine oracle tests: 71 passed;
- widened Recorder replay: completed, results above;
- recent Brain4 apply trace: finished without error;
- documentation audit: failed as documented;
- no live writes or update installs performed.
