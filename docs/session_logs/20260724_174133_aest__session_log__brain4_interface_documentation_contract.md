# Session Log — Brain4 Interface Documentation Contract

**Time:** 2026-07-24 17:41 AEST  
**Scope:** Close Brain4 function/input/output documentation omissions and make
future interface drift mechanically detectable.

## Request

Update the current running documentation/config to cover all Brain4 functions,
inputs and outputs, and update operating instructions so the contract remains
current.

## Baseline findings

- The live registry exposed 61 mutable `brain4_*` helpers:
  7 `input_boolean`, 3 `input_datetime`, 46 `input_number`, 1 `input_select`,
  2 `input_text` and 2 `counter`.
- `HELPER_INVENTORY.md` claimed 55 and still listed four retired v2/cutover
  helpers while omitting seven active numbers.
- Function, input, output, event and file contracts existed across several
  documents but there was no single complete ownership/interface map.
- `repo/docs/` and `repo/config/docs/` differed for seven current documents;
  the EV voltage observer document existed only in the live mirror.
- The running code already had the intended current logic. This change did not
  alter decision formulas, helpers, automations, actuator values or `.storage`.

## Consumer and writer audit

The active Brain4/EV packages, supporting Python engines and selected EV
automations were scanned before editing documentation.

Physical writer result:

| Output | Expected and confirmed writer |
|---|---|
| `select.fox_work_mode` | `brain4_apply.yaml` |
| `number.fox_force_charge_power` | `brain4_apply.yaml` |
| `number.fox_force_discharge_power` | `brain4_apply.yaml` |
| `number.eva_charge_current` | `automations.yaml` ID `1778531474733` |
| `number.eva_charge_limit` | `ev_charge_guard.yaml` |
| `number.fox_export_power_limit` | `foxess_export_curtailment.yaml` |

No entity ID was renamed and no runtime consumer required modification.

## Changes

### New interface contract

Added `docs/brain_v4/BRAIN4_INTERFACE.md` and its byte-identical
`config/docs/brain_v4/BRAIN4_INTERFACE.md` mirror. It now records:

- authority levels and end-to-end data flow;
- every active Brain4/EV function and owner;
- external telemetry, forecast, policy, Recorder and file input contracts;
- units, sign conventions, freshness and failure direction;
- six physical outputs and their sole writers;
- Home Assistant state outputs, mutable accounting/audit outputs;
- events, notifications, logs and persistent files;
- six config-flow/MQTT voltage entities; and
- a generated exact entity-reference appendix.

The generated appendix contains 217 exact entity IDs referenced by the active
packages, engines, selected EV automations and explicit config-flow observer
list.

### Helper inventory

Corrected `HELPER_INVENTORY.md` to the active 61-helper set.

Removed from the active table:

- `input_boolean.brain4_cutover_master`
- `input_boolean.brain4_v2_apply_disabled_confirmed`
- `counter.brain4_agree_count`
- `counter.brain4_disagree_count`

Added:

- `input_number.brain4_anchor_basis_cap`
- `input_number.brain4_grid_cap_margin_kw`
- `input_number.brain4_last_soc_kwh`
- `input_number.brain4_min_charge_kw`
- `input_number.brain4_precharge_price_limit`
- `input_number.brain4_replacement_horizon_hours`
- `input_number.brain4_replacement_refill_window_hours`

Also corrected stale defaults/current package values and the active voltage
helper entity name.

### Enforced audit

Added read-only script:

`/config/scripts/brain4_documentation_audit.py`

It checks:

1. active `brain4_*` helper definitions exactly match the marked helper table;
2. the generated interface appendix matches active configuration references;
3. the physical outputs retain their expected sole writer;
4. config-flow-only voltage entities remain explicitly inventoried; and
5. canonical/mirror current documents are byte-identical when run in the repo.

`--write` refreshes only the generated appendix and never changes Home
Assistant state/configuration.

### Operating instructions

Updated `START_HERE.md`, `CURRENT_STATE.md`, `OPERATING_RUNBOOK.md` and the repo
README to require:

- pre-change all-consumer search;
- interface/helper semantic updates;
- generated appendix review;
- config-entry API/UI use rather than direct `.storage` edits;
- physical-writer verification;
- live registry verification;
- canonical/mirror parity; and
- session-log evidence for every Brain4/EV change.

The newer live-mirror versions of the recent EV/grid documents were copied into
the canonical tree, resolving the pre-existing drift without discarding those
changes.

## Validation

- `python3 -m py_compile config/scripts/brain4_documentation_audit.py` — pass.
- `python3 config/scripts/brain4_documentation_audit.py --write` — pass.
- `python3 config/scripts/brain4_documentation_audit.py` — pass:
  - 61 active helpers;
  - 217 documented exact entity IDs;
  - all physical writers correct;
  - canonical/mirror parity correct.
- `git diff --check` — pass.
- Home Assistant `POST /config/core/check_config` through the management API —
  `valid`.
- Remote `/config/scripts/brain4_documentation_audit.py` — pass with the same
  61/217 result.
- Deployed document/script SHA-256 values matched the local reviewed files.
- Final live registry/API check:
  - 61 mutable `brain4_*` helpers with the documented domain counts;
  - controller armed `on`;
  - shadow mode `off`;
  - manual override `Auto`;
  - operational data fresh `True`;
  - current Brain4 decision `Self Use`; and
  - Home Assistant configuration remained `valid`.
- Existing modified runtime files `brain4_apply.yaml` and
  `brain4_load_profile.py` already matched the host byte-for-byte and were not
  redeployed.

No reload or restart was required because only Markdown and a standalone
read-only Python audit script were installed.

## Deployment and backup

Installed only the reviewed documentation files and audit script. No full
`sync-ha-up.sh` was used, avoiding any possibility of overwriting newer live
`.storage` config-flow state.

Pre-change remote document backup:

`/config/backups_brain4_doc_contract_20260724_1730/`

## Rollback

Restore the four replaced documents from the backup directory, remove
`/config/docs/brain_v4/BRAIN4_INTERFACE.md` and
`/config/scripts/brain4_documentation_audit.py` if required. No Home Assistant
reload/restart or actuator rollback is necessary.
