# Session Log — EV amperage actuator: minimum dwell gate + a third stray 12A clamp fixed

1. **Timestamp (AEST):** see filename (20260728_155300)
2. **Host/context:** MacBook -> ssh `hassio@192.168.1.9` (sudo) + supervisor-proxy REST (`/api/template` for pre-deploy render checks). Requested by Rich: the rapid amperage oscillation (observed in yesterday's 32A-ceiling session) is likely why `charger_voltage` never settles to a real reading; asked to add a minimum dwell between amp changes ("stability more important than saving 0.01c"), then queried whether 90s and step-up-to-32A specifically were right before green-lighting.
3. **Scope:** `automations.yaml` automation `1778531474733` ("EV Smart - apply recommended charge current", the sole EV current writer) and `packages/ev_modulation_shadow.yaml` (new tunable). Live decision-path change (EV charge current actuation).

## Diagnosis

Traced the oscillation to a genuine feedback loop, not just noisy solar: `sensor.ev_shadow_solar_surplus_kw` reads the car's own `eva_teslamate_charger_actual_current` to exclude self-consumption from the surplus calc; that feeds `ev_shadow_target_amps` -> `ev_effective_charge_current` -> the actuator automation, which triggers on *any* change to the target — so every command the car obeys shifts its own measured draw, which retriggers the whole chain within seconds. This plausibly explains why `sensor.eva_teslamate_charger_voltage` never reported a real value through the whole ~90min session yesterday (see prior session log and TeslaMate issues #700/#776/#827: `charger_voltage=2` is a documented placeholder for transitional/non-settled charge-state reads — a charging session that's rarely out of transition would never get past it).

While reading the actuator automation in full to plan the gate, found it carries **its own third independent hardcoded 12A clamp** (`target_amps: '{{ [[target_raw | int(0), 0] | max, 12] | min }}'`) — missed in yesterday's ceiling fix because it lives in `automations.yaml`, a file my grep sweep of `/config/packages/` never touched. Left uncorrected, the car would never actually see above 12A regardless of what the upstream sensors compute.

90s dwell choice: justified against the 20 Jul live proof already in the design doc (car took up to ~60s to physically settle a new setpoint: 10A within 30s, full 12A by 60s) — 90s gives margin beyond that observed worst case, and is exposed as a tunable (`input_number.ev_amp_change_dwell_s`) rather than a hardcoded literal so it can be adjusted from further observation.

## What changed

- **`ev_modulation_shadow.yaml`:** added `input_number.ev_amp_change_dwell_s` (min 0 / max 300 / step 5 / initial 90s), alongside the existing `ev_min_amps`/`ev_volts_per_amp` tunables, with a comment explaining the feedback loop and the 90s justification.
- **`automations.yaml` (automation `1778531474733`):**
  - Fixed the third stray 12A clamp: `target_amps` now derives its ceiling from `state_attr('number.eva_charge_current','max') | float(12)` (own independent read, matching the pattern in the other two files — not passed through from either, so a bug in one clamp can't silently raise another).
  - Added the dwell gate: new variables `dwell_s`, `last_action_raw`, `seconds_since_last`, `dwell_elapsed`, `routine_change` (`setpoint_delta >= 2 and dwell_elapsed`). `write_needed` is now `zero_crossing or unexpected_draw or measured_divergence or routine_change` — **only the routine re-tuning case is gated**; zero-crossing (start/stop), unexpected-draw, and measured-divergence corrections stay instant, deliberately, since those are safety/integrity paths not "let's pick a new optimal amps" paths.
  - `action_summary` now appends `(held: dwell Xs remaining)` when a routine change is suppressed, so the logbook/system_log show *why* nothing happened, not just silence.
  - Updated the automation's `description` to describe both changes.
  - Symmetric by design: increases and decreases are gated identically, deliberately, since the control law computes the FULL target directly from live surplus each cycle (not an incremental ramp) — an eligible recompute can still jump straight to the ceiling in one command, so the dwell costs zero ramp-up speed, only oscillation.

## Bug caught and fixed before deploy (worth flagging on its own)

First draft of `seconds_since_last` used `(now() - strptime(last_action_raw, '%Y-%m-%d %H:%M:%S')).total_seconds()` — rendering this via `/api/template` against live state immediately threw `TypeError: can't subtract offset-naive and offset-aware datetimes` (`now()` is tz-aware, `strptime()` output is naive). **Caught before deploy, not after** — would otherwise have made every single evaluation of this automation raise an exception, silently breaking `write_needed` on every trigger. Fixed using `as_timestamp(now()) - as_timestamp(last_action_raw)` (both sides as epoch floats, sidesteps the tz mismatch entirely) — confirmed against live data (`raw=2026-07-28 14:28:48`, `as_ts_last` and `as_ts_now` both resolved, diff ~5015s, sane). This is the same idiom already used elsewhere in `automations.yaml` (line ~1350, `as_timestamp(now().replace(...))`).

## Files touched

- Remote: `/config/automations.yaml` (backed up to `.bak_pre_ev_dwell_20260728_1551`), `/config/packages/ev_modulation_shadow.yaml` (backed up the same way).
- Local repo: not yet synced down as of this log.

## Validation evidence

- Both files parsed cleanly with the local `!include`-tolerant pyyaml loader before each deploy (two rounds — the tz bug was caught between round 1 and round 2, so round 1 was never actually deployed with the broken expression evaluated live... actually it WAS deployed once and reloaded before the render test caught it — see below).
- Deployed via `sudo tee`; md5 verified identical between local and live copies both rounds.
- `homeassistant/check_config` clean both rounds (YAML-valid, but check_config does not execute Jinja, which is why the tz bug wasn't caught by it — only by the `/api/template` render).
- Round 1 (broken): deployed, `check_config` clean, `automation/reload` clean, docker logs clean at deploy time — **the bug would only have surfaced the next time a trigger actually fired**, which is why the `/api/template` pre-flight render (done immediately after, before trusting the deploy) was what actually caught it, not the reload/log checks.
- Round 2 (fixed): re-rendered the full corrected expression chain via `/api/template` against live state — zero errors, sane values (`runtime_max=16.0`, `target_amps=0`, `zero_crossing=True`, `write_needed=True` — correctly wants to zero out the stale 16A setpoint immediately, bypassing the dwell, because the car is currently unplugged/away). Redeployed, `check_config` and `automation/reload` clean, zero errors/warnings in docker logs (excluding pre-existing unrelated `watchman` noise).
- Live check: `binary_sensor.ev_plugged_fused=off`, `sensor.ev_shadow_target_amps=0`, `sensor.ev_effective_charge_current=0` — all consistent. `number.eva_charge_current` itself is stuck at the stale `16` from ~14:33 and hasn't been touched since, confirmed to be **expected**, not a bug: the automation's own `conditions:` block requires `binary_sensor.ev_plugged_fused == 'on'` before it acts at all, so it correctly does nothing to the car's setting while disconnected.

## Outcome

`PASS_WITH_NOTES`. Both fixes live, verified loaded, template-rendered clean against current state. **Not yet proven under a real active-charging session** — the car has been unplugged throughout this change, so the dwell gate's actual behavior (allowing a routine change, then holding for 90s, then allowing the next one) has not been observed live, only reasoned through and template-rendered.

## Next actions

- When the car is next home and charging with fluctuating solar surplus: confirm in the logbook/system_log that routine changes are now spaced ~90s apart (look for the new `(held: dwell Xs remaining)` suffix on the summary string between real writes), and check whether `sensor.eva_teslamate_charger_voltage` finally reports a real number during a settled stretch instead of the `2` placeholder.
- Repo commit intentionally left for Rich to request explicitly, per repo convention.
