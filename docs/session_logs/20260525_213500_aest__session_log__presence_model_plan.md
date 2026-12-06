# Remote Session Log

- Timestamp (AEST): 2026-05-25 21:35:00
- Host: 192.168.1.9
- Origin: VM (Windows 11 / VS Pro)
- Scope: planning + validation (presence model — garage + deck lighting rewrite)

## Actions

- Discovered current garage lighting implementation in `/config/automations.yaml`: two automations (id `1738319749987` "Turn Off Garage and Laundry Lights" with 20-min AND-gated quiet timer, id `1774164714035` "Garage Ceiling Light - auto turn off" 1h fallback). No upper-bound safety cap. Bench light has no fallback at all. Dashboard markdown in `lovelace.dashboard_lighting` only renders the quiet-time countdown when both motion AND person occupancy are already off, which made it look like there was no auto-off rule.
- Identified key risk: `binary_sensor.garage_person_occupancy` getting stuck `on` would prevent both automations from ever firing — no hard cap, no escape.
- Diagnosed the deeper problem: path-blind logic. We have driveway/laundry/deck-stairs/inside-room sensors that can prove direction of travel; current automation ignores them.
- User confirmed topology: `street → driveway (concentric zones) → (front door | roller door) → garage → laundry door → laundry → deck_stairs → deck → back door`. Single laundry door is the only internal house↔garage path.
- Agreed structural answer: not a "brain", but a **presence model package** with three layers (fused presence sensors, path/state inference, proposed-state signals), one mirror automation, shadow-first cutover, MariaDB validation gate. Same discipline as Brain4, lighter weight.
- User later expanded scope to include **deck lights** as a co-target. Same architecture covers it.

## Validation Queries (MariaDB)

All read-only, against `statistics` and `states` tables. Key findings:

1. **Vehicle-detected vs roller-door correlation (30d):** 53/108 = 49% of roller-close events had a vehicle_detected change within 2 min → demoted to tie-breaker, not primary.
2. **Sensor activity density (30d state changes):**
   - `inside_garage_person_occupancy` / `inside_garage_all_occupancy`: 6997 each (identical source — use _person only). **5.9× more sensitive** than `garage_person_occupancy` (1180).
   - `inside_laundry_person_occupancy` / `_all_occupancy`: 1853 each (identical source).
   - `garage_motion`: 3319, `garage_motion_2`: 2237 (both active, complementary angles).
   - Driveway zones concentric as expected: perimeter 312 > inner 304 > entry 288.
3. **Outbound chain reality check (7d):** 100 laundry-door opens → 60 followed by both `inside_laundry` AND `deck_stairs` activity within ~2 min. **60% hit rate** → strong, real signal worth coding a "3-min traced-out" timer branch around.
4. **Aqara lock identification (14d):** `lock.aqara_smart_lock_u100` had 157 state changes within ±5 min of `deck_cam_person_occupancy:on` events; `a100` had only 35. **u100 = back door, a100 = front door** (also confirmed by raw activity counts: u100 211 changes vs a100 107).

## Files Touched

- Remote: this session log only (`/config/docs/session_logs/20260525_213500_aest__session_log__presence_model_plan.md`). No code or live config touched in this phase.
- Local: registered plan `Garage Presence Model & Path-Aware Lighting Rewrite` (adapted to add deck-lights co-target).
- Local mirror of this log: `docs/session_logs/_mirror_from_ha/20260525_213500_aest__session_log__presence_model_plan.md`.

## Validation Evidence

- All queries returned plausible, well-formed results. No SQL errors.
- Topology assumptions confirmed against real sensor activity.
- No live HA config or package modified — read-only validation pass.
- Live state at end of phase (unchanged from start): existing garage automations still authoritative, `binary_sensor.brain4_grid_health_problem = off`.

## Outcome

- Status: PASS
- Notes: Plan grounded in real data, not assumptions. Confidence high enough to proceed to Phase 2 implementation (shadow stack deployment) this session.

## Next Actions

- Phase 2: deploy `/config/packages/presence_model.yaml` (Layers 1–3), `input_boolean.garage_presence_model_active` (default off), `input_boolean.garage_lights_hold`, `input_boolean.deck_lights_hold`, `input_number.garage_max_on_minutes`, mirror automation (shadow-gated), refresh lighting dashboard with live presence/path/proposed-state/cost panels.
- Phase 3: 48 h shadow soak; MariaDB validation queries (false-off, false-on, timer-attribution) on each light group.
- Phase 4: cutover via master boolean flip if criteria met.
