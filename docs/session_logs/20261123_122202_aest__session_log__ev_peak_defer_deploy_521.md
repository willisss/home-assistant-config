# Session log — EV below-reserve peak deferral deployment (AB#521)

- **Timestamp:** 2026-11-23 12:22 AEST (write 12:21:20, reloads 12:21)
- **AI-WRITE-SYNC:** juniper-avocet-lantern-5307 (previous observed: quartz-plover-tiller-6184)
- **Host/context:** Claude Code in the HA SSH app container, with direct `/config` access and the Supervisor Core API. NUC worktree `/home/rich/projects/ha-ado-ev-peak-defer`.
- **Work Items:** AB#521; PR 46
- **Lane:** Production change. Rich said: "review and deploy approved".

## Scope

Deploy commit ccb1198 (PR 46). Only `/config/packages/ev_modulation_shadow.yaml` and `/config/packages/ev_charge_guard.yaml` change. Nothing else was touched: no restart, no Brain4/Brain5 change, and no `fox_work_mode` writes.

## Actions performed

1. Preflight:
   - Live hashes (c17fe1be…, 271e95d9…) still equal `main`, so there was no drift.
   - The candidates fetched with `git show ccb1198:` are byte-identical to the reviewed files.
   - `grep -c fox_work_mode /config/automations.yaml` returned 0.
2. Backups (owner and mode preserved, 1000:1000 0600):
   - `/config/packages/ev_charge_guard.yaml.bak_20261123_122120_pre_ab521_ev_peak_defer`
   - `/config/packages/ev_modulation_shadow.yaml.bak_20261123_122120_pre_ab521_ev_peak_defer`
3. Wrote both files in place, keeping owner and mode. New hashes: 77ef92b3… (guard) and 8dc4bd84… (modulation).
4. `POST /core/api/config/core/check_config` returned `{"result":"valid"}`.
5. `input_number.reload` returned HTTP 200, then `template.reload` returned HTTP 200.

## Validation evidence

- `cmp` shows both live files are identical to ccb1198.
- New helpers are live: `input_number.ev_hard_minimum_soc` = 25.0 and `input_number.ev_peak_defer_price` = 0.25.
- `sensor.ev_shadow_target_amps` = 32 with branch `grid_via_force_charge`. Inputs at the time: car at 62% (above reserve), buy $0.033, Brain4 in Force Charge. That matches the expected, unchanged behaviour. `sensor.ev_effective_charge_current` = 32. `sensor.ev_charge_recommendation` = "Charge - cheap import", with the new attributes `hard_minimum_soc` = 25 and `peak_defer_price` = 0.25.
- Render check against the **live** files: RESULT PASS on 15 of 15 scenarios, including the 22 Nov replay giving 0 A.
- System log since the reload shows no template, `input_number` or EV errors. The entries present are pre-existing warnings from unrelated integrations.

## Rollback

```sh
cp -p /config/packages/ev_charge_guard.yaml.bak_20261123_122120_pre_ab521_ev_peak_defer /config/packages/ev_charge_guard.yaml
cp -p /config/packages/ev_modulation_shadow.yaml.bak_20261123_122120_pre_ab521_ev_peak_defer /config/packages/ev_modulation_shadow.yaml
```

Then run `check_config` and reload `input_number` and `template`.

## Outcome

PASS_WITH_NOTES. Deployed and verified. The live deferral path has not yet been exercised. That needs the car plugged in at 25–55% while the price is above 25c.

## Next actions

- Soak (AC6): on the next peak evening with the car plugged in below reserve, confirm three things:
  - the branch reads `below_reserve_deferred_peak_price`;
  - the amps are 0;
  - the house battery does not discharge to the EV.
  Then close AB#521.
- PR 46: Rich to complete or merge. The live state already equals the branch.
