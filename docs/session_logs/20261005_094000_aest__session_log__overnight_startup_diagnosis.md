# Overnight load sensor — startup timing diagnosis

Timestamp: 2026-10-05 09:40 AEST
AI-WRITE-SYNC: cedar-lilac-heron-9047
Host/context: live Home Assistant and local intended-state workspace.
Work Item: https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/421
Scope: Read-only diagnosis following collection Task 420.

## Baseline

Read the operator skill, operating contract, START_HERE, runbook and repository
write/log protocols. Previous marker maple-copper-finch-5826 is in commit
1091cb8. Checked the new family absent from the tree and commit history.
All seven pre-existing dirty/untracked paths were preserved.

## Evidence and cause

- Core container started at 2026-10-05 09:15:53 AEST.
- Recorder shows the overnight load profile healthy at 09:13:46: 7.96 kWh,
  ev_subtracted=true, no error.
- Sensor became unavailable at 09:16:10.455.
- Night-window hours became numeric (12.539) at 09:16:15.740, five seconds later.
- At 09:17:40 the consumer used fallback_sawtooth_mean, with a 5.0 kWh house
  load term and 9.57 kWh total requirement.
- Sensor recovered automatically at 09:31:10.638: 7.96 kWh,
  ev_subtracted=true, no error. The consumer changed to shadow_decontaminated
  in the same second (12.5 kWh total at that instant).
- The package sets scan_interval=900 seconds and requires positive window
  hours/nonnegative offset in its availability template. Invalid argument
  defaults are -1. The Python engine returns a null projection for those
  arguments rather than inventing a usable forecast.
- Inspected the installed command_line sensor implementation: it performs an
  initial update when added and schedules subsequent interval updates. The
  command runs before availability is evaluated; a false availability result
  prevents publishing a usable state. There is no configured dependency-change
  retry in this package. This accounts for the exact 15-minute recovery gap.
- Current model has 24 hourly buckets, at least six matched days per bucket,
  100% EV coverage and subtraction ratio 0.81. No engine/data failure is evident.
- Filtered retained Core logs show no matching load-engine/configuration error.
  Eight unavailable entries exist in retained 30-day history; only today's
  episode was correlated with container start in this diagnosis.
- Live package and engine match the collection snapshot:
  package SHA-256 656f658b319ae51f33be0c6ccb57fe1f7071c80a234ce7cf486c8acef470284b;
  engine SHA-256 2617b956fe5ca45e028cfcae3e87e73658d121792345b1da99a7034dda6e3867.

## Interpretation

The earlier collection captured a real but temporary startup outage, not an
established persistent broken model. The startup-order/retry gap is real: during
it the fallback house term was 2.96 kWh below the recovered profile. This is a
model difference, not a measurement of actual overnight consumption or proof
of a physical battery shortfall. The existing CSV and configuration snapshots
remain point-in-time evidence; their unavailability note is not current health.

## Actions, failures and files touched

REST GET, container start/source/log reads and SELECT-only Recorder queries.
One sandbox SSH query was denied and succeeded with approved escalation.
No controller/device settings, HA services, reloads or restarts were invoked.
No direct engine run was needed after natural recovery was established.
Only this new repository session log and its new live mirror under
/config/docs/session_logs/ were written. Azure Boards Task 421 records outcome.

## Outcome and next action

PASS_WITH_NOTES. Root cause supported by timing, configuration and installed
integration code. Current sensor recovered without intervention. A prospective
fix should request one refresh once both night-window inputs become valid after
startup, preserving the invalid-input gate and normal 15-minute cadence. It is
not implemented or deployed by this diagnosis.
