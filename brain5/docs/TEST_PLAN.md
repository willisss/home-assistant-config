# Brain v5 shadow acceptance plan

Canonical expected results: the six criteria in [DESIGN.md](DESIGN.md).
Story: [459](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/459).
Preconditions: isolated observer candidate, no live actuator adapter, existing
controllers remain running. Tests never authorise physical operations.

| Case | Canonical action | Expected result |
| --- | --- | --- |
| 1 | Run the raw-only cycle and static dependency tests with no predecessor entities or files supplied, then inspect the installed manifest and source digest. | The installed shadow runs with only raw integration inputs and no runtime dependency on Brain4 or any predecessor helper, package, model, file or database table. |
| 2 | Run API-boundary and capability tests, reject a service/write request, and compare the four incumbent control-file hashes before and after installation. | The shadow cannot issue Home Assistant service calls, state writes or physical-device commands; existing physical writers and configuration remain unchanged. |
| 3 | Run the brute-force oracle, randomised energy-balance cases, negative-price cases and configured-limit checks; inspect a fresh live shadow plan. | Every valid plan conserves energy, respects reserve and configured power/grid limits, forbids simultaneous opposite flows and matches baseline terminal energy and EV service. |
| 4 | Inject missing, stale, non-finite, overlapping and gapped input fixtures; restart the observer fixture with a saved result and evaluate its expiry. | Missing, stale, non-finite, conflicting or uncovered inputs produce an explicit invalid/degraded result with no actionable live output, and restart never replays an expired plan. |
| 5 | Start the managed shadow app, read its fresh status through ingress, restart only that app and verify a newly generated status; verify stop/uninstall procedures are app-scoped. | The managed app starts successfully, produces a fresh visible status and plan or explicit source blocker, survives its own restart and can be stopped or removed independently. |
| 6 | Review release source/version hashes, test output, preflight comparison, runbook and byte-identical local/live session log; confirm the cleanup/cutover exclusions. | The release includes source/version provenance, meaningful model and isolation tests, drift preflight, rollback/removal instructions and one mirrored session log; cutover and predecessor cleanup remain separately gated. |

Run the repository suite with:

```sh
python3 -m unittest discover -s apps/brain5_shadow/tests -v
```

Record per-case preconditions, action, observed entity/file/process evidence,
Brisbane timestamp, Pass/Fail/Blocked and session-log/release reference in the
native Azure Boards Test Cases, linked to Story 459 using Tested By.

The 14-day prospective soak and future physical handover are separate from these
installation tests. No installation pass qualifies the observer for actuation.

Native Test Cases (each linked from Story 459 using Tested By):

- Case 1: [460](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/460).
- Case 2: [461](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/461).
- Case 3: [462](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/462).
- Case 4: [463](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/463).
- Case 5: [464](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/464).
- Case 6: [465](https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/465).
