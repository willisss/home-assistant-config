# Session Log — Brain4.1 Read-Only Ledger Replay and Documentation

**Timestamp:** 2026-07-20 18:48:22 AEST  
**Scope:** documentation and local analysis tooling only.  
**Functional HA changes:** none.

## Purpose

Persist the results of the read-only Recorder replay requested by Rich and make
the handoff explicit about whether historical replay justifies accelerating the
Brain4.1 cheapest-tranche cutover.

## Read-only harness

Added locally and committed separately before this documentation pass:

- `scripts/brain4_ledger_replay.py`
- `docs/brain_v4/Ground-Up-Model/tests/test_brain4_ledger_replay.py`
- commit `98433df` (`Add read-only Brain4 ledger replay harness`)

The harness permits SELECT/CTE Recorder SQL only, runs the production
`config/scripts/brain4_ledger.py` engine locally, writes reports under a local
temporary directory, and makes no HA service calls or live ledger writes.

## Evidence recorded

- Golden-period benchmark: 273 recorded ledger observations; maximum magnitude
  error 0.000000 kWh; 100% tranche-count agreement; maximum blended-basis
  rounding error $0.00001/kWh.
- 30-day replay: 10,469 ticks; 82 invalid-SoC ticks safely skipped; maximum 17
  tranches; zero SoC/ledger drift; four starting bases converged.
- Targeted 3-day replay: four starting bases also converged, showing three
  uninterrupted days are enough for seed washout when the tick is alive.
- 4,622 five-minute intervals cleared the tranche bar while failing the live
  blended bar, but zero also cleared the corrected replacement-cost gate.
- Closest replacement-aware opportunity remained short by $0.002159/kWh.
- Final replay/live comparison: 16.128 vs 16.116 kWh; replay/live blended basis
  1.913c vs 6.037c; replay/live cheapest 0.040c vs 1.036c; 5 vs 6 tranches.

Conclusion: the engine is validated, but the retained month contains no case
where DECISION 2 would change a sell after replacement economics. Keep the live
shadow running and do not accelerate cutover.

## Documentation changed

- `/config/docs/START_HERE.md`
- `/config/docs/brain_v4/CURRENT_STATE.md`
- `/config/docs/brain_v4/brain4.1-tranche-cost-basis-design.md`
- `/config/docs/brain_v4/OPERATING_RUNBOOK.md`

The runbook now also records a replay trap: do not reuse
`sensor.brain4_replacement_risk_acceptable` directly in a tranche
counterfactual because that sensor embeds the incumbent blended cost bar.
Recompute the forward replacement test independently.

## Safety and verification

- Pre-write live posture: armed `on`, shadow kill-switch `off`, data fresh
  `True`, manual override `Auto`, `select.fox_work_mode` `Self Use`.
- Ledger healthy: 6 tranches, age 1.5 minutes at the pre-write check.
- Backups created beside all four target docs with suffix
  `.bak_pre_ledger_replay_docs_20260720_1846`.
- Local canonical and live SHA-256 hashes matched after copying all four docs.
- No package, automation, helper, `.storage`, ledger JSON, service, reload,
  inverter mode, or EV control was changed.
- HA config validation and domain reload were not applicable because only
  Markdown documentation changed.

The global `sync-ha-down.sh` preflight copied readable files but reported rsync
status 23 for five protected, unrelated files (one audit registry backup, three
ESPHome protected files, and `zigbee2mqtt/secret.yaml`). It produced no tracked
repo changes. The four target docs were separately verified byte-identical across
canonical, mirror, and live copies before editing.
