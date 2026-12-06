# Session log — garage ceiling light scorecard observation

- **Timestamp:** 2026-09-07 20:53:45 AEST
- **AI-WRITE-SYNC:** saffron-wren-compass-3186
- **Host/context:** `~/HomeAssistant` repository and `home.willisss.com` `/config`
- **Scope:** Add a read-only garage-ceiling-light overnight-energy observation
  to the existing Brain4 unified scorecard. No model input, alert state,
  actuator, helper, lighting action or Brain4 decision was changed.

## Actions performed

1. Added `garage_ceiling_light_*` scorecard attributes, integrating
   `sensor.garage_ceilinglight_power` over completed saved evening forecast
   windows. The observer reports coverage, active/high-energy night counts and
   total/mean/max/latest kWh only.
2. Added pure-function test coverage, documentation and the generated exact
   interface reference for the newly observed sensor dependency.
3. Confirmed all live targets matched the repository baseline before upload.
4. Deployed the scorecard script/package and mirrored documentation, ran the
   full HA configuration check, reloaded `command_line` only, and explicitly
   refreshed the scorecard entity.

## Files touched

- Local and live `/config/scripts/brain4_shadow_scorecard.py`
- Local and live `/config/packages/brain4_shadow_scorecard.yaml`
- Canonical/mirrored/live `docs/brain_v4/shadow-scorecard-design.md`
- Canonical/mirrored/live `docs/brain_v4/BRAIN4_INTERFACE.md`
- `docs/brain_v4/Ground-Up-Model/tests/test_brain4_shadow_scorecard.py`
- This local/live session log

## Validation evidence

- Scorecard unit suite: **10 passed**.
- `brain4_scope_audit.py`: **PASS**.
- `brain4_documentation_audit.py`: **PASS**, 63 active helpers / 219 documented
  entity-surface entries.
- `git diff --check`: **PASS**; canonical/mirror documentation pairs are
  byte-identical.
- Live pre-deploy SHA-256 baseline comparison: all script/package/documentation
  targets matched.
- Live `python -m homeassistant --script check_config -c /config`: **PASS**.
- Deployed scorecard direct run and refreshed entity: HTTP 200, state
  `building`, `error: null`, all 8 components healthy, no new attention reason.
- First live observation: 30 completed windows, 100% minimum coverage, 30
  active nights, 14 >=1 kWh nights, 30.590 kWh total, 1.020 kWh mean,
  3.765 kWh maximum and 1.109 kWh latest overnight energy.

## Notes and recovery

- The documentation audit initially reported its generated interface appendix
  stale because this is a new scorecard sensor dependency. Regenerated it with
  the provided `--write` mode; both canonical and mirror copies then passed.
- The command-line scorecard takes longer than the tool's initial 30-second
  output window. Direct execution subsequently returned valid JSON and exit 0.
- Delayed combined-shell state fetches returned no payload after the normal
  command-line reload. Separate API reads confirmed the refreshed live entity.

## Outcome

**PASS.** This is a Recorder `SELECT`-only observer with no consumer outside
its own scorecard package. It neither controls nor requests garage lighting.

## Next actions

1. Investigate the garage ceiling light's intended overnight schedule/state;
   any physical lighting change requires separate explicit approval.
2. Review at least two additional weeks of observer data before deciding whether
   the load model needs an event-aware input. Do not tune the global safety
   buffer from this observer alone.
3. Continue the separate follow-up: trace rare unaudited `Back-up` readbacks and
   split the apply safety-block/cooldown counter.
