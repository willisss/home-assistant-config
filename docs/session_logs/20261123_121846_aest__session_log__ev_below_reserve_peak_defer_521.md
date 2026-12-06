# Session log — EV below-reserve charging defers peak prices (AB#521)

- **Timestamp:** 2026-11-23 12:18 AEST (session from about 11:00 AEST)
- **AI-WRITE-SYNC:** quartz-plover-tiller-6184 (previous observed: tamarack-dunlin-keel-2207, commit 63a7616 and session log 20261123_103917)
- **Host/context:** Claude Code in the HA SSH app container (`/config`), with the read-only HA/Supervisor API. NUC `nuc-dev` reached via `ssh nuc`. Worktree `/home/rich/projects/ha-ado-ev-peak-defer`, branch `work-item/521-ev-below-reserve-peak-defer`, created from `origin/main` (05b7306). The main `home-assistant-ado` checkout (branch 452) was not touched.
- **Work Items:** User Story AB#521 (parent Feature AB#478)
- **Lane:** Production change, source and PR only. Rich: "approved with the suggestions" (build the change with tunable helpers). Deployment needs separate explicit approval after review.

## Scope

On 22 Nov 2026 Eva was plugged in below the 55% reserve during the 36c evening peak, and charged from the house battery at about 7 kW. This change makes below-reserve charging defer while the buy price is above $0.25/kWh, unless SoC is below a 25% hard minimum or trip mode is on. Rich made both decisions on 2026-11-23, and they are recorded on AB#521. Files in scope: `config/packages/ev_modulation_shadow.yaml` (the control law that sets the amps), `config/packages/ev_charge_guard.yaml` (the observer recommendation sensor), and a new render check under `tests/ha_templates/`.

## Actions performed

1. Read-only diagnosis of 22 Nov:
   - Sources: `sensor.fox_battery_soc` history, Brain4 CSV log, EV entity history and 5-minute statistics, Brain v5 shadow `/data/inputs-2026-11-22.jsonl` (a `docker exec` read via NUC `ssh ha`).
   - Findings: plug-in at 18:27 at 50%, then `Charge - below reserve` at 16 A while the price was 36c. Grid draw was 0 and the house battery went from 27% to 14%.
2. Created AB#521 under AB#478 and recorded Rich's decisions in comments: hard minimum 25%, peak defined as buy > $0.25.
3. Drift preflight: live `/config/packages/ev_charge_guard.yaml` (c17fe1be…) and `ev_modulation_shadow.yaml` (271e95d9…) are byte-identical to `origin/main`.
4. `ev_modulation_shadow.yaml`:
   - New YAML helpers `input_number.ev_hard_minimum_soc` (initial 25) and `input_number.ev_peak_defer_price` (initial 0.25).
   - Control-law override changed to `soc < hard_min or trip or (soc <= reserve and buy <= peak_price)`. Above the peak price, below-reserve falls through to the existing source branches: Force Charge grid, battery full, cheap grid and live solar surplus. Otherwise it commands 0 A.
   - New `branch` labels: `OVERRIDE_below_hard_minimum[_laundry_active]` and `below_reserve_deferred_peak_price`.
5. `ev_charge_guard.yaml`: the recommendation mirrors the law, with new states `Charge - below hard minimum` and `Wait - below reserve, peak price`, plus helper attributes. No other config, dashboard or `.storage` consumer reads the recommendation text (checked by grep).
6. Added `tests/ha_templates/ev_peak_defer_render_check.py`. It renders the templates through HA's own engine (`POST /api/template`, render-only) with every input injected, and also runs a regression grid against the pre-change files.

## Files touched

- NUC worktree:
  - `config/packages/ev_modulation_shadow.yaml`
  - `config/packages/ev_charge_guard.yaml`
  - `tests/ha_templates/ev_peak_defer_render_check.py`
  - this log, at `config/docs/session_logs/20261123_121846_aest__session_log__ev_below_reserve_peak_defer_521.md`
- Live: this log only, mirrored to `/config/docs/session_logs/`. **No live config change. Nothing deployed or reloaded.**
- Azure Boards: AB#521 created, with 2 decision comments.

## Validation evidence

- Render check against the new files: 15 of 15 scenarios PASS, including:
  - the 22 Nov 18:27 replay gives 0 A and `Wait - below reserve, peak price`;
  - trip mode gives 32 A;
  - 24% gives 32 A;
  - 25% gives 0 A;
  - 19c gives 32 A;
  - 25.00c charges and 25.01c defers;
  - an unknown price defers;
  - an unknown SoC fails closed;
  - solar surplus of 2 kW while deferred gives 8 A;
  - house battery at or above spill gives 32 A;
  - laundry Active or Heavy interlocks are kept;
  - with the helpers unavailable, the defaults 25% and 25c apply.
- Regression grid: 2,016 combinations of SoC, price, trip, laundry, surplus, mode and battery. 0 failures. 54 combinations change amps, all inside the deferral zone, and each equals the old law with the reserve override removed. Outside that zone, the old and new laws command identical amps.
- Discrimination: the same check fails 10 of 15 scenarios against the unmodified files.
- `git diff --check` is clean, the Python parses, and the YAML loads with `yaml.safe_load`.
- Not yet run: `check_config` on the candidate. It runs at deploy time per `ha-deploy`.

## Rollback

Not deployed. After a deploy, restore the two package backups and reload `input_number` and `template`.

## Outcome

PASS_WITH_NOTES. The change is built and validated by rendering, and the PR is open. It is not deployed.

## Notes

- Overnight at roughly 19c, below-reserve charging resumes as Rich chose. In Self Use, the FoxESS still serves that load from the house battery: Brain4's `ev_protect` declines Force Charge above `buy_aggressive`. This is unchanged and accepted under the profit model, because next-day solar refills the battery.
- `input_number` uses `initial:`, which on this system is the post-restart value. Retuning should be done in YAML.

## Next actions

- Rich: review the PR, then give explicit deploy approval.
- Deploy per `ha-deploy`:
  - back up both packages;
  - write the files;
  - `check_config`;
  - reload `input_number` and `template`;
  - verify `sensor.ev_shadow_target_amps` and its `branch` live;
  - rerun the render check.
- Soak (AC6): one evening with the car plugged in below reserve at peak, with no battery-to-EV discharge. Then close AB#521.
