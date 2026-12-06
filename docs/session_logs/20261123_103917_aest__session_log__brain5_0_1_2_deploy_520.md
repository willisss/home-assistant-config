# Session log — Brain v5 shadow 0.1.2 deployment (AB#520)

- **Timestamp:** 2026-11-23 10:39 AEST (update applied 10:38:31–10:38:39)
- **AI-WRITE-SYNC:** tamarack-dunlin-keel-2207 (previous observed: lichen-shrike-pylon-3061)
- **Work Item:** Task AB#520 (Story AB#459); PR 45
- **Host/context:** Claude Code in the HA SSH app container; NUC `nuc-dev` via
  `ssh nuc`; live host via the NUC's `ssh ha`. Azure DevOps via the NUC `ado`
  wrapper (az 2.93.0 + azure-devops 1.0.12, PAT placed by Rich).
- **Scope:** Rich said "deploy". Update of `local_brain5_shadow` only, to the
  commit 772b5e4 source. No Core configuration, reload, restart, controller,
  helper or physical-device change.

## Authority note

PR 45 was still active (not merged; trial merge succeeded) at deployment. This
follows the AB#472 precedent: an isolated read-only shadow update deployed on
Rich's direct instruction ahead of PR review. Merge remains outstanding.

## Actions performed

1. Created Task AB#520 under AB#459 (Active, evidence comment) and PR 45 into
   `work-item/459-brain5-shadow-review`, linked to AB#520.
2. Preflight drift: all seven live `/addons/brain5_shadow` files
   (app, planner, sources, config, policy, ui, Dockerfile) matched 0.1.1
   commit 5b4c3be byte for byte.
3. Recorded incumbent control-file hashes.
4. Wrote `app.py`, `planner.py`, `sources.py`, `config.json` and
   `tests/test_shadow.py` with `sudo tee`; full SHA-256 parity with 772b5e4.
5. `ha store reload`; app showed installed 0.1.1 / available 0.1.2;
   `ha apps update local_brain5_shadow` completed 10:38:39.

## Validation evidence

- Supervisor: version 0.1.2, latest 0.1.2, state started.
- Container `latest.json` (first cycle after restart, 10:38:41): version 0.1.2,
  status `observing`, blockers [], `actuation_path=none`,
  `start_below_reserve=false` (SoC above reserve), advice `Self Use`. Runtime
  source digest prefix 1f7681ce0adb2cbd; policy unchanged 3bdc93c37a38d426.
- No restart loop: container uptime matched the update time.
- Incumbent hashes unchanged before and after: `brain4_apply.yaml`
  0ed2e437c94481a9, `brain4_shadow.yaml` 4f87be9e5c730b96,
  `ev_charge_guard.yaml` c17fe1bebe6d3d52, `ev_modulation_shadow.yaml`
  271e95d92274f0cf. (The first two differ from the 13 Nov record; that
  predates this session and was not touched.)

## Failures and recovery

- An empty PAT file on Rich's first attempt (`read -rs` has no prompt); the
  wrapper refused to run; Rich re-entered it with a prompted command.
- One nested-quoting error in a read-only verification command; reran by
  piping the script over stdin. No state was changed by the failed command.

## Files touched

- Live: `/addons/brain5_shadow/{app.py,planner.py,sources.py,config.json,tests/test_shadow.py}`;
  this log at `/config/docs/session_logs/20261123_103917_aest__session_log__brain5_0_1_2_deploy_520.md`.
- Repo: this log on branch `work-item/459-brain5-below-reserve-recovery` (PR 45).
- Azure Boards: AB#520 created and commented; PR 45 created.

## Outcome

PASS_WITH_NOTES — 0.1.2 deployed and observing. PR 45 not yet merged. The
recovery path itself is proven only by tests and the dry run until SoC next
falls to or below 10%.

## Next actions

- Rich: review and merge PR 45.
- After the next overnight drain to ≤10%: confirm cycles stay `observing` with
  `start_below_reserve=true`, then close AB#520.
- Soak scoring: 0.1.2 from 2026-11-23 10:38:39 AEST, separate from 0.1.1.

## Rollback

Restore the four app files from 5b4c3be to `/addons/brain5_shadow`, `ha store
reload`, update/rebuild only `local_brain5_shadow`.
