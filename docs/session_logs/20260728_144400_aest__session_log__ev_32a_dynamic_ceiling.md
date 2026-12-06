# Session Log — EV amperage ceiling now tracks the charger's reported max dynamically (32A circuit)

1. **Timestamp (AEST):** see filename (20260728_144400)
2. **Host/context:** MacBook -> ssh `hassio@192.168.1.9` (sudo) + supervisor-proxy REST. Requested by Rich: electrician installed a dedicated 32A EV charger circuit today (~midday); asked to "start wiring solar-follow charging to use the extra headroom."
3. **Scope:** `config/packages/ev_modulation_shadow.yaml` (the amperage control law) and `config/packages/ev_charge_guard.yaml` (`sensor.ev_effective_charge_current`, the sole live consumer of the control law). Live decision-path change (EV charge current actuation).

## Diagnosis

`number.eva_charge_current`'s `max` attribute confirmed live-observed jump from 15 to 32 immediately after the circuit install (13:29 AEST), then observed at 16 later once the car was away from home — confirming this attribute is genuinely dynamic per location/equipment, exactly as the existing code comments already anticipated ("has reported 15, 16 and 32 A at different times").

Both `ev_modulation_shadow.yaml`'s control law and `ev_charge_guard.yaml`'s downstream consumer independently hardcoded a ceiling of `12` A, with an explicit comment: "this circuit is limited to 12 A pending the dedicated electrical circuit." That circuit is now installed. Asked Rich whether to hardcode a new fixed number (e.g. 32, or a conservative ~80% continuous derate to 25) — Rich said it's a dedicated circuit and the ceiling should instead track the charger's live reported max dynamically, not a new fixed literal.

## What changed

- `ev_modulation_shadow.yaml`: removed `{% set max_a = [runtime_max, 12] | min %}`; now `max_a` is just the live `state_attr('number.eva_charge_current','max')` (falls back to 12 only if the attribute is genuinely missing/unavailable — fails toward the old known-safe floor, not toward the new maximum). Updated the `max_amps_safety_cap` attribute from the literal `12` to the same live expression, so it can no longer drift from what's actually enforced. Added dated header note.
- `ev_charge_guard.yaml`: `sensor.ev_effective_charge_current`'s clamp (`[[raw|int(0),0]|max, 12]|min`) changed to read `number.eva_charge_current`'s max independently and fresh (own `runtime_max` variable, not passed through from the control law) — kept as a genuine second, independent safety net rather than removed, since the header of `ev_modulation_shadow.yaml` calls this sensor "the single deliberate live consumer." `hard_max_amps` attribute updated the same way.
- Both files' historical prose comments describing the 20 Jul 0-12A proof test were left untouched (they document what was proven, not a current constraint).
- Design doc `docs/brain_v4/ev-amperage-modulation-design.md` (repo canonical) not yet updated — flagged as a follow-up (see below); it still states "the hard site ceiling is 12 A" in two places.

## Files touched

- Remote: `/config/packages/ev_modulation_shadow.yaml` (backed up to `.bak_pre_32a_dynamic_ceiling_20260728_1444`), `/config/packages/ev_charge_guard.yaml` (backed up the same way).
- Local repo: not yet synced down / committed as of this log.

## Validation evidence

- Both edited files parsed cleanly with an `!include`-tolerant local pyyaml loader before deploy.
- Deployed via `sudo tee`; md5 verified identical between the local edited copy and the live box copy for both files.
- `homeassistant/check_config` REST call returned cleanly (`[]`, no error body).
- `template/reload` called; `docker logs --since 30s` grepped for error/warn/exception: zero hits.
- Live re-grep of both deployed files for the literal `12` found only historical prose and the intentional `| float(12)` missing-attribute fallback — no stray active ceiling left.
- Post-reload live read of `sensor.ev_shadow_target_amps` and `sensor.ev_effective_charge_current`: `max_amps_safety_cap` and `hard_max_amps` both now read `16.0` (car currently away from home, so this reflects whatever the car last negotiated elsewhere, not the new home circuit) — both numbers agree with each other and with `number.eva_charge_current`'s live `max`, proving the two independent clamps are in sync and tracking dynamically as intended. `branch: away`, `requested_amps: 0`, `measured_actual_amps: 0` — car not home right now, so this change had zero live effect on actual charging at deploy time; nothing to observe under load until the car returns and plugs into the new circuit.

## Outcome

`PASS_WITH_NOTES`. Code change is live, verified loaded, and proven internally consistent (both clamps agree, no stray literals, no config errors). **Not yet proven under load** — the car was away during deploy, so the actual effect (charging above 12A, specifically the solar-follow branch drawing more of the midday surplus) has not been observed live yet.

## Next actions

- **First priority:** when the car is next home and plugged into the new 32A circuit, confirm `number.eva_charge_current`'s `max` reads 32 in that context, and watch one real solar-follow charging session to confirm the amperage-modulation behaviour proven at 0-15A on 20 Jul (clean stop, no wake latency, no oscillation) still holds cleanly at the higher range — do not assume it holds linearly to 32A.
- Update the canonical design doc (`docs/brain_v4/ev-amperage-modulation-design.md`, repo copy) — it currently says "the hard site ceiling is 12 A" in two places (lines ~13, ~16) and should be corrected to describe the dynamic ceiling, then pushed up to `/config/docs/brain_v4/` on the box (two-tree gotcha: sync only pulls down).
- Consider whether `ev_min_solar_surplus_kw`'s input_number range (currently max 5 kW) is still an appropriate ceiling now that the car can absorb far more surplus — not changed here, out of scope for this session.
- Repo commit intentionally left for Rich to request explicitly, per repo convention.
