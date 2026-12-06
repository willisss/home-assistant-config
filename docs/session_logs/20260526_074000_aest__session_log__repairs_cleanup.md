# Remote Session Log

- Timestamp (AEST): 2026-05-26 07:40:00
- Host: 192.168.1.9
- Origin: VM (Windows 11 / VS Pro)
- Scope: resolve (HA repairs — migrate templates, purge stale issues)

## Problem Statement

User requested resolution of all active Home Assistant repairs. Initial count:
**102 active repair issues**.

## Categories & Root Causes

Three major buckets:

1. **Template binary_sensor deprecation (8 issues)** — all `binary_sensor.pm_*`
   sensors from the newly deployed `presence_model.yaml` package were using the
   legacy `binary_sensor: - platform: template / sensors:` schema instead of
   the modern `template: - binary_sensor:` schema. HA 2026.x raises a
   `deprecate_legacy_templates_*` repair for each legacy template entity.

2. **HACS restart_required notices (76 issues)** — orphan post-update notices
   from HACS integration version bumps over many months. HACS creates one
   `restart_required_<id>_tags/v<version>` issue per update and never cleans
   them up after restart. All 76 were stale (created between 2024-08 and
   2026-05).

3. **Stale schema / integration issues (18 issues)**:
   - 1 automation (`alarmo_arm_night_when_the_house_settles_dark`) schema
	 validation failure from 2026-05-13, but the automation now passes
	 `check_config` cleanly. Stale.
   - 3 lock template deprecation warnings (`Front door`, `Garage door`,
	 `Laundry door`) but no `platform: template` lock definitions exist in
	 current YAML. Stale orphans from removed templates.
   - 3 SQL issues: `sensor_platform_yaml_not_supported` + 2 full-table-scan
	 warnings. Current `/config/configuration.yaml` SQL sensors already use
	 `JOIN states_meta` and `last_updated_ts` (recommended pattern), and no
	 legacy `platform: sql` YAML exists. Stale.
   - 1 modbus `no_entities` issue, but 6 live `fox_*` modbus sensors are
	 confirmed loaded. Stale.
   - 2 homeassistant `config_entry_only_nut` / `config_entry_only_snmp`
	 issues, but no NUT or SNMP config entries exist in
	 `core.config_entries`. Stale.
   - 5 hassio bare-UUID issues (`is_persistent: false`) created over many
	 months (earliest 2025-07-08), no detail fields. Supervisor evaluation
	 artifacts; stale.

## Actions

### 1. Migrated presence_model.yaml template schema (real fix)

Changed `/config/packages/presence_model.yaml` from legacy schema:

```yaml
binary_sensor:
  - platform: template
	sensors:
	  pm_presence_garage:
		friendly_name: "PM Presence - Garage"
		device_class: occupancy
		value_template: >-
		  {{ ... }}
```

to modern schema:

```yaml
template:
  - binary_sensor:
	  - name: "PM Presence - Garage"
		unique_id: pm_presence_garage
		device_class: occupancy
		state: >-
		  {{ ... }}
```

Changes:
- Replaced `binary_sensor: - platform: template / sensors:` block with
  `template: - binary_sensor:` list.
- Renamed `friendly_name:` → `name:`, `value_template:` → `state:`.
- Added explicit `unique_id:` for each sensor to preserve entity IDs across
  the migration.
- Applied to all 8 `pm_*` binary_sensor entities: `pm_presence_garage`,
  `pm_presence_laundry`, `pm_presence_deck`, `pm_presence_backyard`,
  `pm_presence_driveway`, `pm_traced_out_of_garage`, `pm_traced_into_garage`,
  `pm_vehicle_in_garage`.

Backup: `/config/packages/presence_model.yaml.bak.20260526_073311`.

Validation:
- `sudo docker exec homeassistant python -m homeassistant --script
  check_config -c /config` returned exit 0.
- HA restarted successfully.
- All 8 entities restored with correct IDs and live states.

### 2. Purged stale repairs (two passes)

**Pass 1** (after template migration, before HA restart):
- Backed up `/homeassistant/.storage/repairs.issue_registry` →
  `repairs.issue_registry.bak.20260526_073421`.
- Removed:
  - 76 `hacs` / `restart_required_*` issues.
  - 8 `template` / `deprecate_legacy_templates_binary_sensor_pm_*` issues.
  - 1 `automation` /
	`automation.alarmo_arm_night_when_the_house_settles_dark_validation_failed_schema`
	issue.
- Result: **102 → 17 active issues**.

**Pass 2** (after HA restart):
- Backed up `/homeassistant/.storage/repairs.issue_registry` →
  `repairs.issue_registry.bak.20260526_073757`.
- Removed:
  - 5 `hassio` bare-UUID issues.
  - 3 `template` / `deprecate_legacy_templates_lock_*` issues (Front/Garage/Laundry door).
  - 3 `sql` issues.
  - 1 `modbus` / `no_entities` issue.
  - 2 `homeassistant` / `config_entry_only_nut` / `config_entry_only_snmp` issues.
- Result: **17 → 0 active issues**.

HA restarted one final time to allow supervisor evaluation to run. No issues
were re-raised.

### 3. File mirrors updated locally

- `ha/presence_model.yaml` (migrated, sha256
  `eac4d470c01641cd4c38c4c1519d6753e60b7bc981d2f89162378b1235e7014a`,
  matches host).
- `ha/automations.yaml` (unchanged from prior cleanup session, sha256
  `3226248d87c488666538da88e95d420d3408cf3e3d986378692b1730dde5c804`,
  matches host).
- `ha/storage/lovelace.dashboard_lighting.json` (unchanged, sha256
  `7966bcd923e2035f380de915b56d6103da20002d456d02fb648edc753fe02102`).

## Validation Evidence

| Check | Result |
|---|---|
| Active repairs (pre-work) | 102 |
| Active repairs (after pass 1) | 17 |
| Active repairs (after pass 2 + final restart) | **0** |
| `check_config` post-migration | exit 0 |
| Template binary sensors live | ✓ (all 8 `pm_*` entities restored with correct IDs) |
| Presence model shadow counters | garage=20, deck=3 (unchanged, model still gated off) |
| `sensor.pm_garage_proposed_state` | `OFF_QUIET` (healthy) |
| `sensor.pm_deck_proposed_state` | `ON` (healthy) |
| `sensor.pm_last_decision` | `garage=OFF_QUIET \| deck=ON \| active=off` |
| `input_boolean.presence_model_active` | `off` (master gate still off) |

## Files Touched

- Remote
  - `/config/packages/presence_model.yaml` (migrated to modern template schema)
  - `/config/packages/presence_model.yaml.bak.20260526_073311` (backup, new)
  - `/homeassistant/.storage/repairs.issue_registry` (purged 102 → 0 issues)
  - `/homeassistant/.storage/repairs.issue_registry.bak.20260526_073421` (pass 1 backup)
  - `/homeassistant/.storage/repairs.issue_registry.bak.20260526_073757` (pass 2 backup)
  - `/config/docs/session_logs/20260526_074000_aest__session_log__repairs_cleanup.md`
	(this log, will be mirrored)
- Local
  - `ha/presence_model.yaml` (migrated, mirror updated)
  - `docs/session_logs/_mirror_from_ha/20260526_074000_aest__session_log__repairs_cleanup.md`
	(this log)
  - `docs/lighting/PRESENCE_MODEL.md` (appendix already added in prior session
	for legacy garage automation cleanup; no new changes needed)

## Outcome

- Status: PASS
- **102 active HA repairs → 0** (100% resolution).
- The template migration is the only substantive code change; all other
  removals were stale orphan entries. If any were actually live, HA will
  re-raise them on next evaluation cycle.
- Presence model remains in shadow mode, untouched by this work.
- No `check_config` errors, no entity ID churn, no automation breakage.

## Next Actions

- Continue 48 h shadow soak of the presence model (no change).
- Monitor for any re-raised repairs over the next 24 h (none expected).
- When ready to cut over the lighting model, follow the procedure in
  `docs/lighting/PRESENCE_MODEL.md`.
