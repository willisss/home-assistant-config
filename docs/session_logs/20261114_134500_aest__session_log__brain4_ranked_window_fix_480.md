# Session log — Brain4 ranked window interval-match fix (Task 480), deployed behind shadow mode

- **Timestamp:** 2026-11-14 13:45 AEST (deploy 13:39 AEST)
- **AI-WRITE-SYNC:** garnet-plover-tiller-5207 (previous observed: umber-kestrel-signal-7342)
- **Work Item:** Azure Boards Task #480 (User Story #479, Feature #478); soak continues under Task #481
- **Host/context:** Claude Code on Rich's Mac; branch `work-item/480-ranked-window-match`; live
  writes over SSH (Core REST services, `sudo cp` of one package file). Rich approved the diff
  and the shadow-mode deployment in session.
- **Scope:** repair `sensor.brain4_ranked_buy_window` and `sensor.brain4_ranked_sell_window` in
  `config/packages/brain4_economics.yaml`. No other package, helper, automation or actuator changed.

## Change

- Interval bounds now come from each Amber interval's `start_time`/`end_time`; `nem_date` (the
  interval END) is no longer used as a start. Previously `in_buy_window` / `in_sell_window` had
  never been true (6,248 Recorder rows since 15 Oct 2026), leaving RANKED_SELL, RANKED_BUY and
  ARB_BUY dead.
- The CURRENT delivery interval (from `sensor.amber_general_price` / `sensor.amber_feed_in_price`)
  is now a candidate, because the forecast list never contains it. No valid current interval
  (stale price sensor) means no match: fail closed.
- Ranking fills a duration budget of `rank_*_slots x 30` minutes instead of counting slots, so
  5-minute intervals are weighted correctly.
- Attribute names consumed by `brain4_shadow.yaml` are unchanged; `budget_minutes_used` added.

## Actions performed

1. Preflight: live `brain4_economics.yaml` md5 `daa6ea8b…` equalled repo HEAD base. Controller
   armed, shadow mode off, decision/effective/work mode all `Self Use`.
2. Read-only validation: YAML parsed locally; all ten new templates rendered on the live Core via
   `/api/template` (sell window selected six 30-min evening slots, 180/180 min; current 10.8 c
   interval correctly excluded; synthetic test showed the current interval can be selected/ranked).
3. `input_boolean.brain4_shadow_mode` turned ON (kill switch: compute, do not actuate).
4. Backup: `/config/packages/brain4_economics.yaml.bak_pre_ranked_window_fix_20261114_1340`.
5. Wrote the new package; `check_config` = valid; `template/reload` = 200.
6. Post-deploy: live md5 `25a2d9bc5ac7bed7b7e4999ebfe8ffc5` = repo; ownership restored to
   hassio:hassio mode 600 after a BusyBox `chown --reference` failure; both sensors report
   `6 slots`, `in_*_window` False (correct for 13:39, no ranked slot current), rank 0, budget 180.
   Decision `Self Use`, reason `SELF_USE buy=0.175 sell=0.129 soc=61 bridge=SURPLUS`,
   `select.fox_work_mode` `Self Use`. Core log: only pre-existing watchman warnings.

## Files touched

- Local: `config/packages/brain4_economics.yaml`, this log.
- Remote: `/config/packages/brain4_economics.yaml` (+ backup above); mirror of this log at
  `/config/docs/session_logs/20261114_134500_aest__session_log__brain4_ranked_window_fix_480.md`.
- Live helper state: `input_boolean.brain4_shadow_mode` off -> on.

## Rollback

`sudo cp /config/packages/brain4_economics.yaml.bak_pre_ranked_window_fix_20261114_1340
/config/packages/brain4_economics.yaml` then `template/reload`; leave shadow mode on until the
controller is confirmed sane, then turn it off.

## Outcome

PASS. Shadow mode remains ON deliberately: Task 481 soak must observe RANKED_* reasons (expected
this evening 17:30–20:30 feed-in forecast 36–68 c) before actuation is re-enabled with Rich's
explicit approval.

## Next actions

- Task 481: collect `sensor.brain4_reason` RANKED_SELL/RANKED_BUY/ARB_BUY occurrences and the
  apply-layer would-have-done evidence over at least two days; then shadow mode off on approval.
- Open question kept from review: accept the ~1 minute false reading at each interval boundary
  while Amber delivers the next price (fail-closed), or add a grace period.
