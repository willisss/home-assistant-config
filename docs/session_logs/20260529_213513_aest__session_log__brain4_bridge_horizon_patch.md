# Session Log: Brain4 Bridge Horizon Patch

1) Timestamp (AEST)
- 2026-05-29 21:35:13 AEST

2) Host/context
- Local workspace: /Users/rich/Documents/New project
- Remote HA host: ssh ha with sudo access

3) Scope
- Patch Brain4 bridge required-energy logic to match the design spec: bridge to the next credible refill opportunity, not full-day flexible demand.

4) Actions performed
- Planned patch from spec review.
- Backed up /config/packages/brain4_shadow.yaml.
- Patched sensor.brain4_bridge_required_kwh in /config/packages/brain4_shadow.yaml:
  - house load counted as load_kw * hours_until_refill
  - safety buffer counted fully
  - hot water, EV, and large-load allowance prorated by hours_until_refill / 24
  - EV excluded when EV smart charging is off or Tesla SoC is unknown/unavailable
  - added attributes for house_load_kwh, horizon_fraction, hot_water_counted_kwh, ev_counted_kwh, ev_excluded_reason, large_load_counted_kwh, safety_buffer_kwh
- Validated HA config inside the Core container.
- Restarted Home Assistant Core.
- Updated local and remote Brain4 docs.

5) Files touched
- Remote HA:
  - /config/packages/brain4_shadow.yaml
  - /config/docs/brain_v4/CURRENT_STATE.md
  - /config/docs/brain_v4/OPERATING_RUNBOOK.md
  - /config/docs/session_logs/20260529_213513_aest__session_log__brain4_bridge_horizon_patch.md
- Remote backup:
  - /config/packages/brain4_shadow.yaml.pre_bridge_horizon_patch_20260529_213141
- Local docs:
  - docs/brain_v4/CURRENT_STATE.md
  - docs/brain_v4/OPERATING_RUNBOOK.md

6) Validation evidence
- Config validation passed:
  - sudo docker exec homeassistant python -m homeassistant --script check_config --config /config
- Live post-restart values:
  - sensor.brain4_bridge_status = SURPLUS
  - sensor.brain4_bridge_required_kwh = 1.59
  - sensor.brain4_bridge_available_kwh ~= 31.58
  - sensor.brain4_bridge_gap_kwh ~= -29.99
  - sensor.brain4_bridge_required_kwh attributes: house_load_kwh=0.07, horizon_fraction=0.0042, hot_water_counted_kwh=0.02, ev_counted_kwh=0.0, ev_excluded_reason=ev_soc_unknown, large_load_counted_kwh=0.01, safety_buffer_kwh=1.5
  - sensor.brain4_write_gate_open = True
  - input_boolean.brain4_cutover_master = on
  - automation.arbitrage_brain_v2_apply_foxess_mode = off

7) Outcome
- PASS

8) Next actions
- Watch overnight behavior with horizon-aware bridge logic.
- Consider adding explicit event timing for hot water / EV / known scheduled large loads later, so prorating can be replaced with event-window inclusion where available.
