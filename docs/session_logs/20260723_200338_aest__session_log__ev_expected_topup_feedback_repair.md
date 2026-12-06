# Session log — EV expected-top-up feedback repair

## Timestamp

2026-07-23 20:03:38 AEST

## Host/context

- Live Home Assistant: `ha` / `192.168.1.9`
- Repository: `/Users/rich/HomeAssistant`, branch `main`
- Starting HEAD: `c51236676a3a70ece7d841b1f74a44cd7a558a2a`
- Live host was treated as source of truth; `scripts/sync-ha-down.sh` ran first.
- The sync returned the known rsync exit 23 for protected runtime/audit files.
  Relevant package, automation and documentation checksums were verified
  independently before work continued.

## Scope

Repair the self-latching EV expected-top-up feedback path while preserving the
canonical entity ID and existing fixed-80% policy. This session did not change
the 35% -> 50% reserve-recovery design, EV amperage law, 12 A ceiling, Brain4
decision thresholds, FoxESS work-mode logic or any shadow cutover.

## Baseline

- Brain4 armed `on`, shadow mode `off`, manual override `Auto`, data/forecast
  fresh, write gate open.
- `select.fox_work_mode`: `Self Use`.
- Tesla plugged, fused SoC 56%, target 80%, EV smart charging enabled.
- EV target/requested/actual: 0 A / 0 A / 0 A; charger power 0 kW.
- `sensor.ev_smart_expected_topup_kwh`: 25.9 kWh.
- `input_number.arb_ev_expected_kwh_today`: 25.9 kWh.
- `sensor.arb_ev_forecast_kwh`: 25.9 kWh.
- UI template-helper entry
  `01KRA5DW3RC8NFFJYKWJ66MZW4` read the compatibility input as a minimum while
  automation `1778457788438` copied the sensor back into that input.
- Brain4 already capped the 25.9 kWh raw forecast to physical 56% -> 80%
  headroom (16.8 kWh), containing the active-control impact.

## Actions performed

1. Read the current handoff/runbook and Home Assistant best-practice guidance
   for safe refactoring, automation patterns, helper selection and templates.
2. Mapped all YAML, config-entry helper and dashboard consumers before editing.
3. Added an isolated, zero-consumer
   `sensor.ev_expected_topup_unlatched_shadow` to
   `ev_charge_guard.yaml`.
4. Scenario-rendered the unlatched formula:
   43% -> 25.9 kWh, 56% -> 16.8 kWh, 79% -> 0.7 kWh,
   80% -> 0.0 kWh, 85% -> 0.0 kWh.
5. Backed up and deployed the shadow, ran a valid HA config check, reloaded
   templates, and verified 16.8 kWh live with no consumer or actuator change.
6. Prepared the canonical package sensor and simplified automation
   `1778457788438` to a one-way compatibility writer. An unavailable canonical
   sensor now holds the previous register; disabled smart charging clears it.
7. Verified FoxESS `Self Use`, selected Brain4 `Hold`, disabled EV smart
   charging, and confirmed requested/actual current and power remained
   0 A / 0 A / 0 kW.
8. Backed up package, automation, `core.config_entries` and
   `core.entity_registry`.
9. Staged both YAML files, verified live/local checksums, and obtained another
   valid HA config check.
10. Removed only UI helper entry `01KRA5DW3RC8NFFJYKWJ66MZW4` through HA's
    supported config-flow deletion API. No `.storage` file was edited.
11. Reloaded templates, verified package unique ID
    `ev_smart_expected_topup_kwh_pkg` claimed the exact canonical entity ID
    `sensor.ev_smart_expected_topup_kwh` with no `_2`, then reloaded
    automations.
12. Removed the now-orphaned temporary shadow entity through the entity-registry
    API.
13. Re-enabled EV smart charging. The one-way writer changed the compatibility
    input and `sensor.arb_ev_forecast_kwh` to 16.8 kWh.
14. Restored Brain4 manual override to `Auto`.
15. Updated and published the canonical handoff, current-state, runbook,
    amperage-design, reserve-recovery-design and helper-inventory references.

## Backups

- `/config/packages/ev_charge_guard.yaml.bak_pre_unlatched_topup_shadow_20260723_1955`
- `/config/packages/ev_charge_guard.yaml.bak_pre_unlatched_topup_cutover_20260723_2000`
- `/config/automations.yaml.bak_pre_unlatched_topup_cutover_20260723_2000`
- `/config/.storage/core.config_entries.bak_pre_unlatched_topup_cutover_20260723_2000`
- `/config/.storage/core.entity_registry.bak_pre_unlatched_topup_cutover_20260723_2000`
- Six documentation backups with suffix
  `.bak_pre_unlatched_topup_20260723_2005`

An additional harmless package backup was created as
`/config/packages/ev_charge_guard.yaml.bak_pre_unlatched_topup_shadow_` when a
shell variable expanded locally; the correctly timestamped backup was created
immediately afterwards and verified by checksum.

## Files touched

Live:

- `/config/packages/ev_charge_guard.yaml`
- `/config/automations.yaml`
- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md`
- `/config/docs/brain_v4/ev-amperage-modulation-design.md`
- `/config/docs/brain_v4/ev-reserve-recovery-shadow-design.md`
- `/config/docs/brain_v4/HELPER_INVENTORY.md`
- `/config/docs/session_logs/20260723_200338_aest__session_log__ev_expected_topup_feedback_repair.md`

Repository:

- `config/packages/ev_charge_guard.yaml`
- `config/automations.yaml`
- `docs/START_HERE.md`
- `docs/brain_v4/CURRENT_STATE.md`
- `docs/brain_v4/OPERATING_RUNBOOK.md`
- `docs/brain_v4/ev-amperage-modulation-design.md`
- `docs/brain_v4/ev-reserve-recovery-shadow-design.md`
- `docs/brain_v4/HELPER_INVENTORY.md`
- this mirrored session log

## Validation evidence

- Local YAML parse: PASS.
- `git diff --check`: PASS.
- Pre-shadow, pre-cutover and post-cutover HA configuration checks: `valid`.
- Narrow reloads only: `template.reload`, then `automation.reload`.
- Canonical registry result:
  `sensor.ev_smart_expected_topup_kwh`,
  unique ID `ev_smart_expected_topup_kwh_pkg`,
  `config_entry_id: null`; no `_2`.
- Final top-up path:
  canonical 16.8 kWh -> compatibility input 16.8 kWh ->
  Arb forecast 16.8 kWh.
- Canonical attributes:
  `feedback_input_used: false`,
  target component 16.8 kWh,
  reserve component 0.0 kWh,
  range-buffer component 0.0 kWh,
  charging-continuity diagnostic 0.0 kWh.
- Final Brain4:
  armed `on`, shadow `off`, data/forecast fresh, manual `Auto`,
  write gate open, raw decision `Self Use`, Fox work mode `Self Use`.
- Final EV:
  smart enabled, plugged, 56%, target 80%, effective target 0 A,
  Tesla requested 0 A, measured 0 A / 0 kW.
- Ledger: 6 tranches, age 4.2 minutes.
- Scorecard: 6/6 components healthy; maturity state `building`.
- Live work-mode writer positive control found only
  `/config/packages/brain4_apply.yaml`.
- All standing shadow-isolation greps returned no unexpected consumers.
- State-formula grep found no compatibility-register read; its only canonical
  occurrence is the diagnostic attribute.
- No matching template, automation or top-up errors in the HA system log.
- All six canonical docs matched their live copies by SHA-256.
- No positive EV charging or inverter test was manufactured.

## Outcome

**PASS**

The self-latching 25.9 kWh feedback defect is removed. The live entity now
reports the honest remaining fixed-target requirement and drives the legacy
compatibility path one-way. Active Brain4 behaviour remained conservative and
the future 35% -> 50% recovery policy remains designed but not deployed.

## Next actions

1. Observe the canonical value on the next natural SoC change and confirm it
   declines toward zero at 80%.
2. Continue the clean post-E5 EV modulation soak; do not manufacture a
   positive-current test on the old circuit.
3. Keep the 35% -> 50% reserve-recovery work isolated until its ranked-duration,
   laundry, source-coordination and site-headroom gates are complete.
4. Re-home the remaining three EV config-entry template helpers only as separate
   low-risk hygiene work.
