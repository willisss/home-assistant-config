# Session Log — Remove cutover machinery + legacy v1 controller

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` (sudo) + HA REST + websocket API
3. **Scope:** Final v2/v1 teardown. Brain4 is now the sole inverter writer, system-wide.

---

## Removed

| Target | Lines | Note |
|---|---:|---|
| 3 cutover automations (Master ON / OFF / Sync on Boot) | 218 | pure migration machinery |
| `input_boolean.brain4_cutover_master` | - | dead switch after the above |
| `input_boolean.brain4_v2_apply_disabled_confirmed` | - | v2 latch |
| v2 terms in `effective_desired_mode` + `write_gate_open` | - | see below |
| 2 v2 conditions on the apply automation | - | |
| `Legacy Battery Arbitrage Controller (disabled)` (v1) | 129 | dormant `fox_work_mode` writer |
| 5 registry ghosts | - | 3 cutover + v1 controller + solar_arbitrage_brain_version |
| 9 dead dashboard cards/chips | - | incl. 5 stranded by the earlier purge |

**Net: 403 lines deleted.** `brain4_apply.yaml` shrank ~40%.

## The write gate, before and after

```
before: armed and not shadow and v2_confirmed and v2_inactive and fresh and manual != 'Hold'
after : armed and not shadow                    and fresh and manual != 'Hold'
```

Both dropped terms had degenerated into **constants**: `v2_inactive` read
`not is_state(<deleted entity>,'on')` = always true, and `v2_confirmed` was a latch
that only ever went on. A gate term that cannot change is not a safety check — it is
decoration that hides which conditions actually matter.

**Brain4 is now the only automation in the entire config that writes
`select.fox_work_mode`** — verified: `grep -c fox_work_mode automations.yaml` = 0. The
only two remaining `select.select_option` calls target `select.house_energy` (tariff).

## NEAR MISS — caught before deploy

`str.replace` replaces ALL occurrences. The pattern that stripped the v2 `{% set %}`
lines from `effective_desired_mode` had identical indentation in `write_gate_open`, so
it silently stripped them there too — while line 191 still *used* `v2_confirmed` and
`v2_inactive`. That would have left **undefined variables in the write gate**,
evaluating falsy, and Brain4 would have silently stopped controlling the battery.

Caught by grepping for remaining `v2` refs after the edit rather than trusting the
replace. **Lesson: after a scripted multi-site edit, re-grep the target; a replace that
matched more than intended fails silently.**

## Latent hazard removed

`Brain4 - Arm on Restart` called `automation.turn_off` on
`automation.arbitrage_brain_v2_apply_foxess_mode`, **deleted an hour earlier**. It was
dormant (`needs_restore` = False), but any boolean flip would have fired it against a
non-existent entity — and it runs *before* the actions that re-arm the controller. It
is now rewritten to do only what its name says: restore `shadow off` + `armed on`.

## Validation evidence

```
YAML parsed on-host (HA-tag-tolerant loader) BEFORE upload: all 3 OK
check_config -> valid (before AND after)

WRITE GATE UNCHANGED ACROSS THE CHANGE — the whole point:
  before: write_gate_open True | effective_desired_mode "Self Use" (AUTO_SELF_USE)
  after : write_gate_open True | effective_desired_mode "Self Use" (AUTO_SELF_USE)
  armed on | shadow off | data_fresh True | work_mode Self Use
  automation.brain4_apply_foxess_mode on | brain4_arm_on_restart on

fox_work_mode writers in automations.yaml: 0
v2/cutover/agree entities anywhere: 0
HA log errors: none
```

## NEW FINDING — a THIRD brain generation (not actioned)

The final sweep used a wider pattern and found **6 live `arbitrage_brain_*` entities**
(no `_v2`) — an older v1-era brain, distinct from the v2 family:

```
input_boolean.arbitrage_brain_controller_armed      off
input_select.arbitrage_brain_manual_override        Auto
input_number.arbitrage_brain_solar_headroom_buffer  2.0
sensor.arbitrage_brain_decision                     "Self Use - reserve p..."
sensor.arbitrage_brain_control_state                "Recommendation only"
sensor.arbitrage_brain_reason                       "Recommendation only."
```

**Nothing in live config or the live dashboard references any of them** — verified.
They are UI-created config entries (`.storage`), pure dead weight, still computing.

NOT removed: they predate today and were outside the stated instruction ("cutover
machinery and the legacy v1 controller" — the v1 *automation* is gone). Flagged for a
decision. Note my earlier v2 sweeps missed these because the filter was
`solar_brain|arbitrage_brain_v2`, which does not match `arbitrage_brain_*` or
`solar_arbitrage_brain_version`. That last one WAS my own orphan (from the
`templates.yaml` purge) and has been cleaned.

## Files touched

- Remote: `packages/brain4_{apply,shadow}.yaml`, `automations.yaml`,
  `.storage/lovelace.dashboard_brain4_shadow`
  (backups `*.bak_pre_cutover_removal_20260717_2030`,
  `lovelace...bak_pre_v2_card_cleanup_20260717_2035`)
- Local: same; md5 parity confirmed on all three YAML files.

## Outcome

**PASS** — cutover machinery and v1 controller gone, write gate provably unchanged,
Brain4 sole writer, zero log errors.

## Next actions

- **Decide on the 6 orphaned v1-era `arbitrage_brain_*` entities.**
- 74 unrelated pre-existing restored-ghosts in the registry (lazy_kevin, assist_mic,
  watchman...) — cosmetic, unrelated to the brain, left alone.
- Restart HA sometime to clear the 2 inert YAML agree counters.
- Sell side STILL never executed.
