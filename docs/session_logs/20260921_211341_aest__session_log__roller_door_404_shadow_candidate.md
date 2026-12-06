# Session log — AB#404 roller-door safety observation candidate

- Timestamp: 2026-09-21T21:13:41.631157+10:00
- AI-WRITE-SYNC: cedar-lantern-keystone-4826
- Host/context: isolated `/private/tmp/ha-404` worktree from Azure main `6933382`;
  read-only Home Assistant/Frigate inspection over SSH and HA API.
- Work: Story #404, design #405, implementation #406, later soak/release #407.
- Scope: canonical design, deterministic offline policy engine, disabled-by-default
  observation adapter, replay tests, draft PR and ADO evidence. No live candidate deployment.

## Baseline and actions

1. Read workspace safety, write-sync/session-log and Azure operating contract.
   Observed local predecessor `river-cerulean-biscuit-1972` and Azure baseline
   predecessor `topaz-wombat-keystone-5184`; new family checked absent in worktree
   and all commit messages. Existing dirty files were preserved.
2. Compared live semantic hashes of manual toggle, arrival webhook and departure
   opener with Azure main: all match. Garage presence package byte hash also matches.
3. Confirmed late Drive update was the initiating event; same-car driveway zone
   sequence and ended garage event predate the unwanted second open.
4. Read installed Frigate persistence implementation. Its saved Event query is
   not an authoritative live-object inventory. Recorded helper inconsistency,
   obsolete comparison entity and unresolved exact historical persistence timing.
5. Added pure observation engine, bounded same-car direction tracking and consumed
   session memory, safe epoch/gap reset, and proposed stationary qualification.
   Added queued HA observer and result sensor; no physical-service path exists.
   Live adapter refuses to invent source-qualified Tesla telemetry.
6. Copied the six original ADO action/expected-result scenarios verbatim to the
   canonical design. Defined minimum 7-day / 10-natural-cycle soak and listed
   blockers. Positive synthetic tests are explicitly not live-readiness evidence.
7. Prepared source branch/draft PR and linked evidence to ADO. #404/#405/#406
   remain active; no acceptance item or promotion is declared complete.

## Files touched

Local candidate:
- `config/scripts/roller_door_shadow.py`
- `config/packages/roller_door_safety_shadow.yaml`
- `tests/test_roller_door_shadow.py`
- `docs/garage/roller-door-safety-404.md`
- `config/docs/session_logs/20260921_211341_aest__session_log__roller_door_404_shadow_candidate.md`

Remote: only this new log at `/config/docs/session_logs/20260921_211341_aest__session_log__roller_door_404_shadow_candidate.md`.
No production configuration was copied, reloaded, restarted or operated.

## Validation

- `python3 -B -m unittest discover -s tests -v`: 27 tests PASS.
- Recorded-incident replay: no would-open on the delayed blank-to-D event.
- Real CLI/base64 adapter roundtrip and malformed-input handling tested.
- Installed Home Assistant automation, individual trigger, template, input_boolean
  and shell_command schemas validated in an isolated, unstarted HA context; all
  Jinja compiled. This is candidate schema validation, not a live config reload.
- Local YAML parse PASS; live/repo fingerprints match; diff whitespace checked.
- Schema inspection confirms installed shell_command.reload exists, so a future
  scoped shadow deployment need not restart Core.

## Failures and recovery

- Resource server alias lookup unavailable: used the HA skill-guide fallback.
- Local PyYAML absent and sandbox package download blocked: installed it only in
  `/private/tmp/ha404-venv` after approved network access.
- A Core-container supervisor URL probe did not return API JSON; abandoned it and
  used existing HA tools. No credential was printed or persisted.
- Two exploratory `/api/garage` probes stalled; identified and terminated only
  those two session-owned `python3 -` processes. HA Core remained running.
- Initial schema harness required HA's event-loop/Hass context and current schema
  names; repaired the harness and reran successfully. No candidate schema defect
  was hidden and no service was called by the harness.

## Outcome: PASS_WITH_NOTES

The first observation candidate is reviewable. It is **not the completed fix**:
source-aged Tesla stationary telemetry, live garage parking coverage/identity,
arrival-path integration, reviewed deployment and real soak remain outstanding.
The current production gear opener has not been disabled; the user's answer to
that separate temporary-mitigation question was still pending at log creation.
The observation helper has not been installed or enabled. No door command ran.

## Next actions

Resolve source and parking evidence under #405, complete the live adapter and
arrival integration under #406, review/merge before scoped observation deployment,
and collect the frozen #407 soak/test evidence before any production cutover.
Keep manual controls available. Rollback must not silently restore the known
unsafe gear opener. Preserve one automatic door-command owner at eventual cutover.
