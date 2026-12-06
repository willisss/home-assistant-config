# Session Log — Step 2: EV decontamination of the overnight load profile

1. **Timestamp (AEST):** see filename
2. **Host/context:** MacBook -> ssh `ha` (sudo) + supervisor-proxy REST + recorder DB + core-container python
3. **Scope:** `config/scripts/brain4_load_profile.py`, `config/packages/brain4_load_shadow.yaml`. Shadow-only — feeds no decision; no Hold required. Step 2 of the six-step reviewed plan (Step 1 = grid cap, live earlier today as 4ca269d).

---

## What changed

**Engine** (`brain4_load_profile.py`):
- Subtracts a conservative LOWER-BOUND of Tesla draw from each matched hourly
  load sample: `hourly_mean_amps × 0.190 kW/A`
  (`sensor.eva_teslamate_charger_actual_current`, LTS from 2026-07-17 19:00).
- Samples with no matched EV row are EXCLUDED, never zero-filled.
- GATE: all 24 hour-of-day buckets need ≥5 matched days →
  `ev_subtracted: true`; otherwise falls back to the raw all-samples profile
  (pre-change behaviour) with `ev_subtracted: false`.
- Emits `ev_subtracted`, `ev_kwh_removed`, `ev_coverage_pct`,
  `excluded_samples`, `ev_comparator_kwh`, `ev_removal_ratio`, `ratio_ok`,
  `matched_days_min`.
- `--as-of "YYYY-MM-DD HH:MM:SS"` (DB-local) replaces NOW() in the window, the
  EV join and the cursor — real replays are now possible.
- Headers rewritten: the old "KNOWN LIMITATION … resolve before cutover" is
  resolved by exactly this change; the do-not-use-voltage-entities trap is
  documented (Fleet volts idle at 2 V and gutted a prototype subtraction:
  2.5/8.8 kWh).

**Package** (`brain4_load_shadow.yaml`): the eight new fields added to the
explicit `json_attributes` list; header documents the gate contract — any live
consumer (Step 3) must require `ev_subtracted == true`.

## Pre-freeze validation (data, not assumption)

- 0.190 kW/A vs Fleet voltage during ACTIVE charging (>100 V filter, 246
  samples/30 d): min 196 V → 0.190 is a true lower bound. FROZEN.
- Comparator on the live window: amps×0.190 = 7.598 kWh vs integrated TeslaMate
  power 8.788 kWh → ratio 0.865 ∈ [0.65, 1.00].

## --as-of replay results (engine run offline in the core container)

```
night    gate  ratio  cov%   proj    physical(→07:36)  delta
20→21    fail  0.949  42.8   9.528   6.05             +3.48   (outlier night; fail-safe over)
21→22    fail  0.949  57.2   9.19   10.08             −0.89   tracks ≤1.5
22→23    fail  0.949  71.7   9.478   9.68             −0.20   tracks ≤1.5
NOW(23)  PASS  0.838  86.7   8.912   —                —       first gated window
```

**Honest correction to the plan's expectation:** as-of 22 Jul can only ever
reach 4 matched days (telemetry starts 17 Jul 19:00) — it is *flagged*, not
gated evidence. The gate first passes for windows ending 23 Jul. Physical truth
here is measured to sunrise+1h (07:36), superseding the earlier 06:15-truncated
quick scores.

## Deployed + verified live

```
check_config valid · command_line.reload 200 · md5 parity both files
sensor.brain4_shadow_overnight_load = 8.389 (decontaminated)
  ev_subtracted True · ratio 0.838 (ratio_ok) · coverage 86.7% · matched_min 5
downstream shadow sensors recomputing; live decision untouched (Self Use)
docker log: no related errors (only unrelated ecovacs cloud noise)
```

Test artifact `/config/.newprof_test.py` removed. Backups:
`*.bak_pre_ev_decontam_20260723_1832`.

## Step 3 gate status

**Still BLOCKED, correctly:** the first gated, decontaminated projection is
tonight's (8.39–8.91 kWh depending on cursor). Score it against physical truth
at dawn (~07:36, SoC drawdown + import − EV) and require |delta| ≤ 1.5 kWh, plus
an as-of 24 Jul gate pass. If both hold, Step 3 (cutover under verified-Self-Use
→ Hold) proceeds. Step 4 (ranked engine, inert) can be built in parallel — it
does not depend on Step 3.

## Outcome

**PASS** — Step 2 complete; evidence honest; cutover gate armed for tomorrow
dawn.
