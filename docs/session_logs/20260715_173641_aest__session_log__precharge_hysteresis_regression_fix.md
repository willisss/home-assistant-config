# Session Log - Precharge Branch Hysteresis Fix (Regression from Round 2)

- Timestamp: 2026-07-15 17:36:41 AEST
- Host/context: Local Mac (Claude Code), SSH to `ha`, HA REST API, recorder MariaDB.
- Scope: Fix a regression introduced by yesterday's cloudy-day pre-charge branch (session 20260715_092623), found during today's post-deploy review of all four July 14/15 patches.

## Finding

Reviewing today's `select.fox_work_mode` history (38 changes, above the <15
target) showed a genuine new chatter pattern:

```
13:42:50  Force Charge  PRE_CHARGE_OVERNIGHT soc=98 buy=0.08 limit=0.10
13:50:00  Self Use
13:56:50  Force Charge  PRE_CHARGE_OVERNIGHT soc=98 buy=0.08
14:05:00  Self Use
14:11:50  Force Charge  PRE_CHARGE_OVERNIGHT soc=98 buy=0.08
... 5 cycles between 13:42 and 14:41
```

The pre-charge branch added yesterday used a hard `soc < 98` cutoff with no
hysteresis — the exact same bug pattern fixed for `aggressive_buy_ok` on
2026-07-14, freshly reintroduced in the new code written immediately after
that fix. SoC drift across the 98% boundary (charge nudges up, self-use lets
it drift back down) caused the repeated Force Charge <-> Self Use cycling.

Other round 1/2 fixes were confirmed working correctly during this same
review: zero Force Charge events above `buy_limit` ($0.20) all day; only 1
cost-basis anchor jump (the intentional one from this morning's fix); the
99%-SoC `aggressive_buy_ok` hysteresis holding cleanly (buys spaced 25-40 min
apart, not flapping).

## Fix

Same hysteresis technique as the existing `aggressive_buy_ok` fix, applied
to the pre-charge branch in both `Brain4 Decision` and `Brain4 Reason`:
new `precharge_soc_cutoff` / `precharge_soc_cutoff_pc` = `99.5 if
current_mode == 'Force Charge' else 98`, replacing the bare `soc < 98`
condition.

## Validation

- `check_config` valid.
- input_number/template/automation reloads succeeded.
- `sensor.brain4_decision` / `sensor.brain4_reason` render correctly
  post-reload (Self Use, SoC 94-99 depending on source, no errors).
- Docker log sweep (3 min): no new errors.

## Files Touched

Remote: `/config/packages/brain4_shadow.yaml`
(backup: `.bak_pre_precharge_hysteresis_20260715`).
Local repo: same via sync-ha-down.sh + this session log.

## Outcome

PASS

## Next Actions

- Re-check `select.fox_work_mode` daily change count over the next few days;
  expect a further drop from today's 38 now that this regression is closed.
- Continue treating "patch a hysteresis-prone boundary" as a checklist item
  for any future price/SoC threshold added to brain4_shadow.yaml.
