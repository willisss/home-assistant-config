# Session log — agent-workflow r1.0.1 repository pilot

- **Timestamp:** 2026-09-19 16:49:21 AEST
- **AI-WRITE-SYNC:** `river-cerulean-biscuit-1972`
- **Host/context:** local Home Assistant intended-state workspace; Azure Boards
  Task #376, child of User Story #375.
- **Scope:** repository-only copy and offline validation of the reviewed r1.0.1
  agent-workflow foundation.

## Boundaries

No Home Assistant configuration, state, service, integration, pipeline, Azure
Repos remote, Azure Wiki, or physical device was accessed or changed. No policy
proposal was adopted. Operational soak and acceptance remain excluded while the
timing item is open.

## Baseline

- Local source validation began from
  `adb8414a74565e5518d079b14a1e6d4536b85613`. Before Azure Repos publication,
  the work was rebuilt onto Azure Repos `main` at
  `f4a84b8e2c399358edbd9a25e95ed454cb93d257`, because the two histories have
  no common ancestor.
- The Azure review commit contains the same verified 141-file package and this
  log only; the initial unrelated-history draft branch is superseded.
- Pre-existing dirty paths were preserved and excluded from this transaction.
- Observed predecessor marker: `cedar-orbit-quartz-8264` in the latest
  agent-squad-guide commit.
- The new marker family was checked absent from the worktree and commit history
  before the first content write.

## Actions performed

1. Rechecked the reviewed source at
   `/private/tmp/ha-package-review-r101/candidate`: 140 listed payload hashes
   passed, with `SHA256SUMS.txt` as the 141st package file.
2. Copied exactly that 141-file source tree to `agent_workflow/`. The source and
   destination compare byte-for-byte.
3. Ran the reviewed offline suite with bytecode generation disabled. An initial
   invocation rejected an absolute output root, and a subsequent invocation
   created a protected `tools/__pycache__/` path before the package guard
   stopped it. The cache was removed, the destination was rechecked, and the
   corrected run used an external relative output root.

## Files touched

- **Local:** `agent_workflow/` — the exact 141-file r1.0.1 package.
- **Local:** this log at
  `config/docs/session_logs/20260919_164921_aest__session_log__agent_workflow_r101_pilot.md`.
- **Remote mirror:** `/config/docs/session_logs/20260919_164921_aest__session_log__agent_workflow_r101_pilot.md`.

## Validation evidence

- Immutable checksum control anchor:
  `1db071b8ad1e17cd3096e86bb14c831cde44438e0c1bf52974e7e00197e319bf`.
- Manifest anchor:
  `a9070c0e559c80accb159ab321af6d4e6ae0edd36435c5dfe7f81046135c6f47`.
- Destination: 141 files; `sha256sum -c SHA256SUMS.txt` verified 140 listed
  files with zero failures; source/destination diff was empty.
- `git diff --cached --check` reported pre-existing whitespace inside preserved
  r1.0.1 evidence, its inactive proposed patch, and one supplied integration
  document. Those files remain byte-identical to the reviewed source; no
  normalisation was applied.
- Offline run: 162 tests, 160 passed, 0 failures, 0 errors, 2 optional skips;
  implementation SHA-256
  `e69a73fa82d3775006bfa12138681c6feba2027e735033b98caf67cfa8594077`;
  source unchanged during the run. Evidence is at
  `/private/tmp/ha-r101-pilot-376-20260919/`.
- Azure Repos review branch is based on its actual `main` history, so its pull
  request contains only this scoped pilot commit.
- Azure-base recheck: the 141-file tree again matched the reviewed candidate;
  the offline suite again reported 162 tests, 160 passed, 0 failures, 0 errors,
  and 2 optional skips. Evidence is at
  `/private/tmp/ha-r101-pilot-376-azure/`.

## Outcome

**PASS_WITH_NOTES.** The scoped repository foundation and offline validation
are complete. The corrected runner invocation is the applicable evidence; the
earlier rejected invocation and generated-cache recovery are retained here.

## Next actions

Perform independent review of the resulting repository integration, then use a
path-scoped commit and review process. Any policy adoption, active runtime
configuration, pipeline registration, operational soak, deployment, or Home
Assistant change requires separate scope and authority.
