# Session Log — Retire v2: drop agreement tracker, purge v2 blocks

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` (sudo) + HA REST + **websocket** API
3. **Scope:** Remove the v2 fossil. 49 v2 entities -> 0.

---

## Scope was bigger than "delete the v2 blocks"

Inventory before deleting changed the plan twice:

1. **`templates.yaml` is NOT a v2 file.** 761 lines, 67 template entities: only **20**
   were v2; **47 had to survive**, including Brain4's own dependencies
   (`house_overnight_energy_avg_7d_clamped`, `grid_export_power_kw`,
   `fox_home_load_power`, `grid_import_power_kw`). Surgical extraction, not file
   deletion.
2. **15 v2 entities were not in YAML at all** — UI-created template helpers living in
   `.storage/core.config_entries`, invisible to git. My first slug-based map missed
   them because UI helpers carry no `unique_id:` in any file. Required the
   config-entries API, not a file edit.

## What was removed

| Target | Method | Result |
|---|---|---|
| Agreement tracker (2 counters, 2 automations, `brain4_agrees_with_v2`, 2 v2 attrs) | package edit | removed |
| 20 v2 template entities | surgical excise from `templates.yaml` | 762 -> 531 lines |
| 7 v2 helpers | excise from `configuration.yaml` | 542 -> 499 lines |
| 4 v2 automations | excise from `automations.yaml` | 4285 -> 4000 lines |
| 15 v2 UI template helpers | `DELETE /api/config/config_entries/entry/<id>` | 15/15 OK |
| 3 v2 UI helpers (counter/input_text/input_datetime) | websocket `<domain>/delete` | 3/3 OK |
| 29 orphaned registry entries | websocket `config/entity_registry/remove` | 29/29 OK |

**Total: 632 lines deleted from version control; 49 v2 entities -> 0.**

## Deliberately NOT removed

- **`Legacy Battery Arbitrage Controller (disabled)`** (id 1770108898713, 128 lines in
  `automations.yaml`) — a dormant v1 `select.fox_work_mode` writer. Out of the stated
  scope ("v2 blocks"); it is OFF. Flag for a decision.
- **The cutover machinery in `brain4_apply.yaml`** (~200 lines, ~20 refs to the
  now-deleted `automation.arbitrage_brain_v2_apply_foxess_mode`). The write gate is
  FINE — `not is_state(<deleted>,'on')` renders **true**, verified live
  (`v2_apply_inactive: True`), exactly as `brain4_apply.yaml:15` anticipated. But the
  cutover automations call `automation.turn_off` on an entity that no longer exists,
  so a future cutover_master toggle would error at step 1. **The whole cutover path is
  now vestigial — there is nothing left to cut over from.** Removing it is the natural
  next step and would drop the last v2 references.

## Safety rails used

- Backed up `configuration/templates/automations.yaml` (`*.bak_pre_v2purge_20260717_2005`)
  AND `.storage/{core.config_entries,core.entity_registry,counter,input_text,input_datetime}`
  — **git does not cover `.storage`**, so file backups were the only rollback there.
- All three files confirmed **live==repo before editing** — no stale base.
- YAML parsed on-host with an HA-tag-tolerant loader BEFORE upload (pyyaml alone fails
  on `!include`).
- Verified 47 survivors by name post-excise, incl. Brain4's four dependencies.
- Confirmed the 15 config entries produced **zero** non-v2 entities before deleting.

## Validation evidence

```
check_config -> valid (before AND after)
reloads: input_boolean/input_number/input_datetime/input_text/template/automation all 200

v2 entities        : 49 -> 0
agreement entities :  5 -> 0
HA log errors re: template/v2/missing entities: none

BRAIN4 HEALTHY:
  decision Self Use | work_mode Self Use | data_fresh True | bridge SURPLUS
  cost_basis 0.08 | cost_basis_valid on | required_sell 0.1509 | replacement 0.18
WRITE GATE OPEN (with v2 automation deleted):
  effective_desired_mode Self Use | armed True | shadow_mode False | v2_apply_inactive True
EV GUARD INTACT:
  ev_effective_charge_current 0A | reason "BLOCK not-charge-rec (Hold - enough charge)"
  brain4_solar_surplus_power_kw 0.0 | v2_parity "v2 retired/absent"  <- degraded as designed
only unavailable: the 2 pre-existing Energy-dashboard cost ghosts (not caused by this)
```

## Useful fact established

**`input_number.reload` does NOT re-apply `initial:`** — snapshotted all 50 brain4
helpers before/after a reload: zero changes. The `initial:` trap fires on **restart**
only. (Checked because the cost-basis helpers' `initial:` implies a 0.169 basis; a
reload resetting them would have corrupted the sell bar semi-persistently, since
`needs_anchor`'s drift test would not have caught a 3.4 kWh gap.)

## Outcome

**PASS** — v2 fossil fully retired, Brain4 and EV charging verified healthy, zero
collateral.

## Next actions

- **Remove the vestigial cutover machinery** from `brain4_apply.yaml` (last v2 refs;
  cutover would error if ever re-run).
- Decide on the dormant v1 `Legacy Battery Arbitrage Controller`.
- **Restart HA** at some point to clear the 2 YAML-defined agree counters (no reload
  service for the counter domain) — they are inert.
- Confirm `v2_parity` — now permanently "v2 retired/absent"; remove the attribute.
- Sell side still never executed.
