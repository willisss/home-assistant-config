# Session Log — Tranche Ledger Shadow Was Silently Dead for 2 Days (fixed)

**Timestamp:** 2026-07-19 21:50:00 AEST
**Run type:** interactive (Rich present).
**Scope:** located the Brain4.1 tranche cost-basis shadow, found it dead since
2026-07-17 20:15, root-caused and fixed. **No decision path changed** — the
ledger remains shadow-only.

## Trigger

Rich asked where "the FIFO sectional charge cost model" shadow lives. Locating it
surfaced two problems: a naming error in the docs, and a dead component.

## Finding 0 — it is not a FIFO model (doc defect)

`docs/brain_v4/brain4.1-tranche-cost-basis-design.md` was titled
"Tranche (**FIFO**/parcel) Cost-Basis Design", but FIFO was **explicitly
considered and rejected** in that same document (§4 alternatives, §10 DECISION 1):
"oldest ≠ cheapest and it can consume cheap midday solar before an older
expensive parcel."

What is implemented is **cost-ordered**, not arrival-ordered:
`brain4_ledger.py:100` — `sorted(tranches, key=lambda t: t["cost"], reverse=not
cheapest_first)`. Self-use discharge = **most-expensive-first**; sell discharge =
**cheapest-first**. Title corrected and a naming note added.

## Finding 1 — the shadow had been dead for 2 days

`/config/brain4_ledger.json` and `_summary.json` were last written
**2026-07-17 20:15**. Box time at discovery: 2026-07-19 21:37. The
`brain4_ledger_tick_shadow` automation was `on` and firing every 5 min
(`last_triggered` 21:35), and `sensor.brain4_ledger` looked perfectly healthy —
it was serving the last good JSON via `cat`, and a stale-but-valid file is
indistinguishable from a fresh one at the sensor level.

Frozen state: `tranche_count: 1`, `cheapest == dearest == blended == 0.08`. With
a single tranche the model is **degenerate** — it returns exactly what the
blended basis it is meant to replace returns. Any shadow comparison run against
this would have compared the model to itself and "passed" meaninglessly.

## Root cause — whitespace-stripping Jinja glued two CLI arguments together

`brain4_ledger.yaml`'s `shell_command` is a **folded (`>`) scalar**. On 2026-07-17
a comment was added above `--seed-basis` explaining the 999-sentinel clamp, using
the whitespace-stripping delimiters. YAML folds the block's lines with spaces,
then Jinja strips them, producing:

```
--mode "Force Charge"--seed-basis 0.1178
```

`shlex.split` yields `--mode` = `'Force Charge--seed-basis'`, leaving `0.1178` as
a stray positional → argparse exits 2 → **nothing written**.

**The patch that killed it was the patch meant to protect it** — the seed-basis
clamp added the same day to stop a 999 sentinel corrupting every tranche.

Why it went unnoticed for two days:
- `shell_command` returns `[]` (success) regardless of the script's exit code.
- Nothing was logged. (Note: `/config/home-assistant.log` **does not exist** on
  this instance — logs are only in `docker logs homeassistant`. An earlier grep
  against that path in this same session returned empty and was wrongly read as
  "no errors". Use `sudo docker logs homeassistant`.)
- The `command_line` sensor `cat`s a file that still parsed fine.

## Fix

Replaced the stripping delimiters with plain `{# … #}` and documented the trap
inline. Backup: `brain4_ledger.yaml.bak_pre_jinja_ws_fix_20260719_2145`.

Self-inflicted follow-on caught during the fix: the explanatory comment initially
contained the closing stripped-comment token **literally**, which terminates a
Jinja comment early and would have injected prose into the command. Rephrased to
describe the delimiters rather than spell them.

## Verification

Rendered the template via `/api/template` and `shlex.split` the result — the
check the old code could not pass:

```
[10] '--mode'        [11] 'Back-up'      [12] '--seed-basis'   [13] '0.1193'
```

9 flags, 0 glued tokens. (An assertion in the throwaway check hardcoded 8 flags
and printed "STILL BROKEN"; the config was correct, the assertion was wrong.)

**Live confirmation — the ledger is computing again:**

| | before (frozen 17 Jul) | after (21:45) |
|---|---|---|
| mtime | 17 Jul 20:15 | 19 Jul 21:45 |
| tranche_count | 1 | **2** |
| cheapest / dearest | 0.08 / 0.08 | **0.08 / 0.08531** |
| total_kwh | 15.3216 | 14.5032 |

Distinct cheapest/dearest costs = the model is doing the one thing it exists to
do, for the first time since 17 Jul.

## Incidental — transient `Back-up` work mode, self-corrected

`select.fox_work_mode` read `Back-up` at 21:43:12 while `brain4_decision` and
`effective_desired_mode` both said `Force Charge`. `foxess_inverter_modbus_watchdog`
fired at **21:42:48**, 24 s earlier. Read as a transient modbus read during an
integration bounce, **not** a bad write by Brain4 — `Back-up` is a valid option in
the select's enum and appears in no Brain4 branch. Brain4 re-asserted `Force Charge`
on its next apply cycle. No action taken; noted in case it recurs.

## Consequence for the Brain4.1 cutover decision

The "3–5 day shadow period" before flipping DECISION 2 has **not** been served.
Real shadow runtime is 15–17 Jul (~2 days), then two days dead. The clock restarts
now (2026-07-19 21:45). **Do not flip DECISION 2 on the strength of the existing
comparison.**

## Next

1. Let the ledger accumulate 3–5 genuine days from 2026-07-19.
2. Re-check `tranche_count` > 1 and reconciliation drift periodically — a return
   to a single tranche is the signature of it silently degenerating again.
3. Consider a staleness guard on `sensor.brain4_ledger` (e.g. availability keyed
   off `last_update` age) so a frozen ledger presents as `unavailable` rather
   than as healthy data. This whole class of failure was invisible precisely
   because a stale file reads as valid.
