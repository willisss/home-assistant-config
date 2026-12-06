# Tariff assessment — controller and interval input collection

Timestamp: 2026-10-05 09:33 AEST
AI-WRITE-SYNC: maple-copper-finch-5826
Host/context: Home Assistant live /config and local intended-state workspace.
Work Item: https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/420
Scope: Read-only controller/Amber collection; required audit record only.

## Baseline and authority

Read the operator skill, agent operating contract, START_HERE, write-sync and
session-log protocols. Preserved all seven pre-existing dirty/untracked paths.
Observed predecessor marker river-cerulean-biscuit-1972 in commit 8c8a1b8 and
the latest local repository session log. Checked the new marker family absent
from the workspace and commit history. The newer live October 3 audit log has
no marker; it was read for context and left unchanged.

## Actions and evidence

- Read live packages/scripts, energy-related shared YAML excerpts and current
  helper/sensor states. No service calls, settings changes, reloads or physical
  operations were performed.
- Compared 31 full source files against the workspace. Live brain4_apply.yaml
  and brain4_shadow_scorecard.yaml differ; exported live copies and a diff.
  Neither source tree was reconciled or overwritten.
- Queried Amber usage in 40 seven-day-or-shorter batches, January 1–October 4.
  All requests returned HTTP 200. Available recent data: July 6–October 4,
  52,416 channel rows. Earlier responses were empty.
- Included the existing May 13 cached API export covering May 10–12, adding
  1,728 rows. Retained its distinct provenance and correction-age caveat.
- Exported 54,144 billable channel rows, 27,072 paired five-minute intervals,
  94 complete days, no duplicates or unpaired intervals. Preserved raw times,
  source prices/costs and signs. Derived nominal interval starts from end minus
  five minutes because source start times are one second after the boundary.
- Captured 121 runtime helper/device-setting/counter values and 259 related
  states. The overnight profile is unavailable and the live reserve uses
  fallback_sawtooth_mean. Recorded this limitation without repairing it.
- Export-limit helper and device readback are 30,000 W; explicitly distinguished
  these from permitted/achievable export evidence.
- Checked credential-like assignments (zero matches), parsed 23 YAML files,
  parsed Python sources, verified source/output hashes and ZIP integrity.

## Failures and recovery

- Sandboxed Azure CLI session-file access and redirected SSH were denied;
  retried through explicit approved escalation.
- Core-container API access returned HTTP 401. Used the documented SSH add-on
  environment and REST GET connection instead; no credentials were copied.
- Initial sanitisation mistook the ordinary homeassistant platform name for a
  secret value. Corrected that false match and recaptured sources; all 31 full
  exported files now match live hashes without substitutions.
- System and bundled Python lacked PyYAML. Used the existing workspace Python
  environment for syntax validation; no dependency installation was needed.

## Files touched

- Local generated package: /private/tmp/ha-tariff-inputs-20261005/ and its ZIP.
- Temporary collection/build scripts and data: /private/tmp/ha-tariff-work/.
- Repository: this log only, on work-item/420-tariff-input-collection.
- Remote: new mirror of this log under /config/docs/session_logs/ only.
- Azure Boards: Task 420 records collection scope and outcome.

Package ZIP SHA-256:
d17a80e74e196731443eac8ba7f5e639bf86554ce86f03f71b9a5ce65ab070af

## Outcome

PASS_WITH_NOTES. Requested starting package assembled. January–early July
coverage remains incomplete apart from the three cached May days. No claim of
full-year history, tariff savings, approved export capacity or live model health.
Generated interval data and runtime snapshots are intentionally outside Git.

## Next actions

Use the package to identify assessment gaps. Recover older Amber intervals if
available, confirm scenario preferences and expected summer changes, then assess
the trial through June 30, 2027. Additional HA history, controller diagnosis and
tariff changes remain outside this collection scope.
