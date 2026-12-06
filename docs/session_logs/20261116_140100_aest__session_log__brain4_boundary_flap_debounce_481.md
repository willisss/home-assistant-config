# Session log — Task 481: boundary-flap debounce deployed to Brain4 apply

- **Timestamp:** 2026-11-16 14:01 AEST
- **AI-WRITE-SYNC:** flint-otter-gable-4407 (previous observed: umber-wren-sextant-3317)
- **Work Item:** Azure Boards Task #481 (User Story #479, Feature #478)
- **Approval:** Rich, in session: "apply the fix" (after "approve debounce" was offered).
- **Lane:** Production change. Owner: Brain4 apply (`automation.brain4_apply_foxess_mode`), the single
  writer of `select.fox_work_mode`. No physical action requested or taken; the inverter stayed in Self Use.

## Change

`config/packages/brain4_apply.yaml`, patch `docs/brain_v4/task481-boundary-flap-debounce.patch`: a
non-safety exit from Force Discharge or Force Charge to Self Use now waits 20 s. If the desired mode changes
back within that time, `mode: restart` cancels the run and the next run is a no-op. Safety returns (stale
data, grid-cap hazard) are not delayed. Root cause and evidence: session log
`20261116_132600_aest__session_log__brain4_profile_v2_cutover_prep_486_481.md` §3.

| Step | Result |
|---|---|
| Live md5 before = patch base | f91bd203b36c2e68ffae5c8854787bd2 (match) |
| Backup | `/config/packages/.brain4_apply.yaml.bak_pre481_20261116_1401` (md5 f91bd203…) |
| Live md5 after | 2351ddace0e7d910f1509b0289313e0e (= repo), hassio:hassio 600 |
| check_config | valid |
| Reload | `automation.reload` only, HTTP 200; no Core restart |
| After | apply automation on, ran 14:03:00 without error; armed on, shadow off; mode Self Use = desired |

## Verification still to do

16 Nov evening: at each 5-minute roll during a RANKED_SELL, `select.fox_work_mode` should stay in Force
Discharge (no sub-second Self Use rows), and `counter.brain4_apply_count` should not rise by two every
5 minutes. A genuine end of sale should switch to Self Use within about 20-40 s.

## Rollback

```bash
sudo cp -p /config/packages/.brain4_apply.yaml.bak_pre481_20261116_1401 /config/packages/brain4_apply.yaml
# then POST /core/api/services/automation/reload
```
Repo: revert the commit that carries this log.
