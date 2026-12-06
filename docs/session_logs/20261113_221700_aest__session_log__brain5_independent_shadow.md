# Brain v5 independent shadow design, implementation and installation

Timestamp: 2026-11-13 AEST; transaction preflight 22:17:00, final runtime
verification 22:51 AEST.
AI-WRITE-SYNC: juniper-otter-horizon-7624
Host/context: `/Users/rich/HomeAssistant`, Azure Boards/Repos, HA Supervisor,
new app `/addons/brain5_shadow` and its private `/data` directory.
Work Item: [Story 459](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/459)
under Feature 448. Native Tested By cases: 460–465.

## Authority and scope

Rich explicitly requested autonomous completion of the full design and an
installed, self-contained shadow independent of Brain4 and earlier controllers,
to enable later cleanup. This superseded the prior drafting/handoff-only scope.
Routine shadow design defaults were delegated. The agreed self-consumption
baseline, 10% reserve and initially unchanged live EV policy were retained.
Physical operation, live handover and predecessor removal were not authorised.

## Actions and design decisions

1. Re-read governance, safety, operator/bundled skills and write/log protocols;
   identified Feature 448 and created linked Story 459 before implementation.
   Revised structured planning fields to the new scope, then copied six exact
   canonical criteria from DESIGN.md to Feature/Story acceptance fields.
2. Used branch `work-item/459-brain5-independent-shadow`. Verified the previous
   marker `saffron-orbit-cedar-5821` in commit 337933f and the live log. Checked
   the new marker family against worktree and all commit-message history.
3. Froze the shadow requirements/input contract in `docs/brain_v5/DESIGN.md`
   before collecting v5 history. Prior draft documents now explicitly point
   to that successor contract. Added TEST_PLAN and RUNBOOK, including removal,
   later cutover/cleanup and all live-promotion blockers.
4. Verified raw source formats, active EV target 100%, dynamic current ceiling,
   hardware battery maximum 100%, mixed 5/30-minute Amber slots and Solcast
   half-hour power units. Stored no location coordinates or copied credentials.
5. Implemented a standard-library-only local managed app with no Core package,
   helper, SQL database, prior engine, old EV/Arb derived entity or predecessor
   state-file dependency. Its Core client only permits whitelisted GET reads.
   The app has no actuator adapter, HA service call or state-write path.
6. Implemented finite-state dynamic programming with losses, signed grid flow,
   PV curtailment, reserve, inverter/power/grid limits and exactly matched
   baseline terminal energy and fixed EV service envelope. Forecast conditional
   comparisons are not reported as realised savings. EV coupling, equipment
   physics/limits and forecast calibration remain live-promotion blockers.
7. Implemented an independent, time-weighted raw house-minus-EV load profile,
   own as-observed forecast/plan archives plus raw PV/grid/battery/load meter
   evidence, bounded retention, atomic state, corruption preservation, explicit
   expiry, ingress UI and a private status API. No precise location is retained.
8. Created native Test Cases 460–465 with canonical action/expected text in the
   native Steps field and Tested By links to Story 459.
9. Validated locally, then ran a read-only live-input preflight in an isolated
   temporary directory. The valid app identity produced a mature seven-day
   profile and a valid roughly 24-hour plan in 6.64 seconds. No physical test
   was manufactured.
10. Pinned the official Python 3.13 slim base by digest. Created a new local app
    directory only after an absence check, verified all 11 candidate files, and
    installed/started `local_brain5_shadow` through Supervisor. Enabled only
    this app's boot-auto/watchdog. No Core restart or component reload occurred.
11. Restarted only the shadow and verified a new unexpired plan with preserved
    private profile. Rebuilt only the shadow for the final raw-meter evidence
    adapter, after guarding prior source by its hash and rerunning all tests.
12. Checked final status, archive creation, HTML/status HTTP 200, source/policy
    parity and unchanged incumbent controller hashes. Published this one new
    session log to the live session-log directory and verified parity.

## Final installed evidence

- App: `local_brain5_shadow`, protected, version 0.1.0, started, boot auto,
  watchdog enabled; no host ports, privileged devices, Docker socket or config
  share; no Supervisor management permission.
- Runtime container on this release: `app_local_brain5_shadow`.
- Source digest:
  `112acad9042eb0327b6144bf9c44dc6de7fd954edfd64527bd5d4e969f91b4a6`.
- Policy digest:
  `1c2ef42f15cdf8dc3a59cd53a5c806617a80be20ab64bb262862a9a0278850c4`.
- Official base digest:
  `e48f59cdba69a3cbd9ed2cf0f348d90d45a8d350d98134cf1070bc106ee9ed90`.
- Final fresh result generated 22:51:10 AEST: `observing`, 54 intervals,
  23.647-hour horizon, minimum six valid profile days in each half-hour bucket,
  no missing meter sources, `actuation_path=none`, `live_promotion_ready=false`.
- Private prospective archive exists and was about 406 kB at final inspection.
- All 17 unit/integration tests pass. Coverage includes a brute-force oracle,
  30 seeded random dispatch scenarios with per-step conservation/limits,
  negative import/export prices, exact terminal/EV comparison, invalid source
  conditions, unit/duration/coverage checks, API/capability isolation, HTTP write
  rejection, retained EV health, corruption recovery and restart expiry.

Incumbent control hashes matched before and after installation:

| Live file | SHA-256 |
| --- | --- |
| `brain4_apply.yaml` | `9707235015649fafe8cfdfddf43178706c9b0468eefac1d61a098320c27e4192` |
| `brain4_shadow.yaml` | `9204eaa32cc43213f573393d6f5b9376ce05482da300d0fc444b8d90e68febbc` |
| `ev_charge_guard.yaml` | `c17fe1bebe6d3d52d4e6f20f7d3a9ad7d1e20e137cacea4aba2f00e1c74dc348` |
| `ev_modulation_shadow.yaml` | `271e95d92274f0cf3e96412ec40a99f8ea6d56f8c91c2e1e2aec840ca032abca` |

Pre-existing repository/live apply drift was preserved, not repaired. No actuator
command, old helper change, old writer disable, restart of Core or cleanup of
prior controllers occurred. Unrelated alarm/workspace changes were untouched.

## Failures and recovery

- Initial tests had two fixture/assertion errors (slot count and an AST scan
  matching non-HTTP `method` fields); corrected the tests and reran successfully.
- The localhost HTTP test was blocked by sandbox socket permission; reran with
  approved execution. HTTP error resources were then explicitly closed, and a
  non-finite archive regression was added. Final suite passes without warnings.
- The first canonical-criteria extraction included other numbered design lists;
  narrowed the extraction to the exact criteria section before any field update.
- A temporary Core-container preflight identity lacked the app's Core proxy
  permission and returned invalid input. Repeated under the documented SSH app
  API identity, obtaining a valid live preflight. The installed app uses its own
  Supervisor-managed token. Tokens were not printed or copied to source/data.
- Some documentation URL guesses failed; followed the official navigation to
  the relevant app, ingress and Supervisor endpoint documentation.
- The app-management store-refresh tool required a slug; used the documented
  Supervisor store reload endpoint instead, then discovered the local app with
  the connected app inventory tool.
- A proxy request supplied an unsupported HTTP-mode summarise option; removed
  it. The connector's direct-network proxy then returned the expected 403 from
  the ingress-origin restriction. Did not relax that restriction or open a port.
- An old `addon_` container-name assumption failed; discovered and used the
  current `app_` name. A legacy CLI log read was deprecated/unauthorised; used
  verified app metadata and its own local status/HTML endpoints instead.
- Chrome could not reach `home.willisss.com` (ERR_ADDRESS_UNREACHABLE). A separate
  ingress-session probe returned HTTP 400 because a user ID was required.
  No user was impersonated, authentication bypassed or permission weakened.
  Browser ingress/visual QA remains pending from a normal signed-in HA session;
  the app's running worker, HTML/status server and restart are verified. The
  installation Test Case records this partial UI-verification limit.

## Files touched and validation

- Local source: `apps/brain5_shadow/` (only owned app source/tests/docs/ignore
  files; no runtime data or credentials).
- Local design: `docs/brain_v5/` requirements, historical outline, DESIGN,
  TEST_PLAN and RUNBOOK.
- Local/live: this one new session log at matching
  `/config/docs/session_logs/20261113_221700_aest__session_log__brain5_independent_shadow.md`.
- Live source: new `/addons/brain5_shadow/` only; private app `/data` is managed
  by Supervisor. Temporary preflight data remained in clearly named `/tmp`
  directories, outside production configuration and Git.
- Azure Boards: Feature 448, Story 459 and Test Cases 460–465.
- The source PR must contain only this app/design/log and exclude unrelated
  pending local commits. The isolated experiment is installed by Rich's explicit
  current authorisation; merging the engineering baseline and any production
  promotion remain separate review steps.
- Validation: 17 tests, Python compilation, JSON parsing, local doc links,
  scoped whitespace checks, source/policy parity, restart/freshness evidence and
  remote log readability/parity. Core YAML validation/reload was unnecessary:
  no Core configuration was changed. Supervisor accepted the app manifest/build.

## Outcome and next actions

PASS_WITH_NOTES: independent shadow installed and collecting prospective
evidence. The worker is autonomous, self-contained and read-only. Full browser
ingress/visual QA is pending; the 14-day prospective soak, calibrated value/
physics review, live cutover and predecessor cleanup are not complete or
authorised by installation. Keep the delivery Feature/Story open for acceptance
and source review rather than treating an installation as promotion readiness.

Next: inspect the page from a normal HA session; review the scoped source PR;
allow the shadow to accumulate at least 14 complete days and the named events.
Keep all live physical owners in place until a separately reviewed handover and
zero-consumer cleanup plan is approved.

## Rollback

Stop only `local_brain5_shadow`. Preserve wanted private evidence before app
uninstall, then remove only its verified local source directory if desired.
No physical-mode restore, old-controller overwrite, Core restart or previous
component removal is needed. Preserve this historical log and the Git record.
