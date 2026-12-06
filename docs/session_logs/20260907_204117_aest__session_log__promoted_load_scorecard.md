# Session log — promoted load scorecard calibration

- **Timestamp:** 2026-09-07 20:41:17 AEST
- **AI-WRITE-SYNC:** cobalt-tern-astrolabe-4837
- **Host/context:** `~/HomeAssistant` repository and `home.willisss.com` `/config`
- **Scope:** Add recurring, observation-only calibration for Brain4's promoted
  EV-decontaminated overnight-load model. No decision condition, threshold,
  actuator, helper or control reload was changed.

## Actions performed

1. Confirmed the live scorecard script, package and mirrored design document
   matched the repository baseline before deployment.
2. Added a separate `promoted_load_*` scorecard metric family. It selects one
   saved promoted-model output nearest 17:00 AEST per day, honours its stored
   offset/horizon and `ev_subtracted` gate, then compares it with native load
   less TeslaMate measured charger power over that exact completed window.
3. Added pure-function regression coverage and documented the distinction from
   the existing whole-site statistical-distribution `load_*` metrics.
4. Deployed the scorecard script, package and mirrored design document; ran HA
   configuration validation; then reloaded `command_line` only. The temporary
   restored `unavailable` state was resolved by an explicit
   `homeassistant.update_entity` refresh.

## Files touched

- Local and live `/config/scripts/brain4_shadow_scorecard.py`
- Local and live `/config/packages/brain4_shadow_scorecard.yaml`
- Canonical `docs/brain_v4/shadow-scorecard-design.md` and its local/live
  `/config/docs/brain_v4/shadow-scorecard-design.md` mirror
- `docs/brain_v4/Ground-Up-Model/tests/test_brain4_shadow_scorecard.py`
- This local/live session log

## Validation evidence

- Repository unit suite: **9 passed**.
- `brain4_documentation_audit.py`: **PASS**, 63 active helpers / 218 documented
  entity-surface entries.
- `git diff --check`: **PASS**.
- Live pre-deploy script/package/design-document SHA-256 values all matched the
  repository baseline.
- Live `python -m homeassistant --script check_config -c /config`: **PASS**.
- Deployed scorecard direct run: `error: null`, all 8 components healthy.
- Post-`command_line.reload` scorecard: HTTP 200; state `building`,
  `error: null`; no attention reason introduced. The new live metrics were:
  30 outcomes, mean error -0.673 kWh, MAE 1.107 kWh, RMSE 1.467 kWh,
  22 under-forecast / 8 over-forecast nights, 60.0% within ±1 kWh,
  P90 shortfall 1.874 kWh, and 100% minimum native/EV-power coverage.

## Notes and recovery

- Local `py_compile` first failed only because macOS denied its default global
  bytecode-cache write. It passed with `PYTHONPYCACHEPREFIX` in `/private/tmp`.
- An initial isolation grep used GNU grep's `-E` flag with ripgrep and failed
  before producing a result. It was replaced with ripgrep's native regex form
  in the final validation.
- The immediate combined-shell fetch after `homeassistant.update_entity` returned
  no state payload; a separate API fetch confirmed the refreshed state and all
  new attributes.

## Outcome

**PASS.** The recurring metric is live and remains structurally isolated:
Recorder `SELECT` analysis only, no HA service/API path in the engine, and no
Brain4/EV control consumer.

## Next actions

1. Let the metric accumulate; investigate the few high-load outlier evenings
   before proposing any safety-buffer or profile change.
2. Review the metric alongside battery/energy-meter outcome evidence before any
   tuning decision; this scorecard evidence alone is not cutover authority.
