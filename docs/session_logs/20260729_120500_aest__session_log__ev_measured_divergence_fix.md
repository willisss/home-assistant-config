# Session Log — Fixed a dwell-gate bypass: measured_divergence compared against the wrong reference

1. **Timestamp (AEST):** see filename (20260729_120500)
2. **Host/context:** MacBook -> ssh `hassio@192.168.1.9` (sudo) + supervisor-proxy REST (`/api/template`). Found while answering Rich's routine "how are we doing today?" check-in — investigated the EV charging history overnight (first real test of yesterday's dwell gate) and found it wasn't actually working during active modulation.
3. **Scope:** `automations.yaml` automation `1778531474733` (the EV current actuator, same one touched twice yesterday). Live decision-path change.

## Diagnosis

Pulled `number.eva_charge_current` history since the car got home yesterday (16:28 onward). Long stretches were genuinely stable (0A held 8h overnight, 32A held ~10min three separate times) — but a burst at 08:22-08:25 this morning oscillated every 2-30 seconds, almost as fast as the pre-dwell behaviour. Pulled the logged `input_text.ev_smart_last_action` strings for that window: every single write in the burst had `measured_divergence` (one of the three instant-bypass conditions, deliberately left ungated) evaluating true.

Root cause: `measured_divergence` compared `actual_amps` against `target_amps` — the **brand-new** target just computed — instead of `setpoint_amps`, the value actually commanded last cycle. `actual_amps` reflects whatever the car was doing under the OLD setpoint at the instant a new target is computed (it hasn't ramped yet), so this comparison is almost always true right after any real target change — not because the car failed to obey anything, but because the new target and the old actual are simply different by definition. This let nearly every routine solar-follow re-tuning bypass the dwell through this second door, defeating most of yesterday's fix during actively fluctuating periods. The bug predates yesterday (same expression existed before) but was harmless then, since `setpoint_delta >= 2` alone already bypassed unconditionally — my dwell change only gated that ONE path and didn't account for this second, already-true-most-of-the-time path satisfying the same `write_needed` OR.

Also checked whether the dwell fix at least helped `sensor.eva_teslamate_charger_voltage` settle: it did not — zero state changes recorded since 16:00 yesterday, including during the clean 10-minute stable 32A holds. So voltage-settling isn't actually gated by command frequency the way hypothesised; more likely a persistent TeslaMate/account-level placeholder regardless of stability (consistent with the GitHub issues, just not fully explained by the modulation-speed theory from yesterday).

## What changed

`automations.yaml`, automation `1778531474733`: `measured_divergence` now reads
```
{{ setpoint_amps > 0 and actual_valid and actual_amps > 0 and ((setpoint_amps - actual_amps) | abs) > 2 }}
```
(was comparing against `target_amps`). Semantically this now asks "is the car failing to follow what we last told it" rather than "does the car's current draw differ from the target we just picked" — the latter is trivially true immediately after almost any real change and isn't a fault condition.

## Files touched

- Remote: `/config/automations.yaml` (backed up to `.bak_pre_measured_divergence_fix_20260729_1205`-ish, exact suffix timestamped at backup time).
- Local repo: not yet synced down as of this log.

## Validation evidence

- Rendered both the isolated bug case and the fix via `/api/template` against synthetic values matching the exact historical scenario (`target=4, setpoint=7, actual=7`): old expression → `True` (incorrectly bypasses), new expression → `False` (correctly gated). Second synthetic case (`target=4, setpoint=4, actual=7` — genuine "car not obeying"): new expression → `True` (correctly still bypasses) — confirms the fix doesn't break the case it's meant to catch.
- Rendered the full corrected variable chain against live current state via `/api/template`: zero errors, `write_needed=False` (target=setpoint=actual=16, nothing to do, dwell not elapsed but irrelevant since no change is needed anyway).
- YAML parsed cleanly with the local `!include`-tolerant loader before deploy (86 automations, unchanged count).
- Deployed via `sudo tee`; md5 verified identical between local and live copies.
- `homeassistant/check_config` and `automation/reload` both clean; zero errors/warnings in docker logs (excluding pre-existing unrelated `watchman` noise).
- Confirmed via `GET /api/config/automation/config/1778531474733` that the live loaded config has the corrected expression.

## Outcome

`PASS_WITH_NOTES`. Fix deployed and verified loaded/rendering correctly. **Not yet observed under a real active-modulation burst** — need to watch the next time solar surplus is choppy (partly cloudy morning) to confirm the dwell actually holds now, and check whether the burst frequency drops to something close to once per 90s rather than every few seconds.

## Next actions

- Watch the next active-modulation period (ideally partly cloudy, similar to today's 08:22-08:25 burst) for the `(held: dwell Xs remaining)` suffix appearing between real writes, confirming the gate now actually holds.
- The `charger_voltage` mystery is still open and looks independent of modulation stability — worth a fresh look (maybe check whether ANY TeslaMate-connected vehicle/account ever reports it for AC home charging, vs only DC/Supercharger, next time there's a session to observe).
- Repo commit intentionally left for Rich to request explicitly, per repo convention.
