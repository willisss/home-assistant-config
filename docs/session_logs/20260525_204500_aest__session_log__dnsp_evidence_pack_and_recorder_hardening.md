# Session Log - DNSP Evidence Pack + Recorder Hardening

Date: 2026-05-25 ~20:45 AEST
Agent: Brain v4 Codex (Windows VS)
Trigger: After MariaDB forensic pull revealed 14 hours >253V on grid, user approved all three follow-on actions: (1) recorder retention bump, (2) max-voltage SQL sensors, (3) CSV export for DNSP submission.

## Background - DNSP explainer recorded
DNSP = Distribution Network Service Provider (Energex for this site). Owns LV poles/wires/transformers and is statutorily responsible for keeping point-of-supply voltage within AS 60038 range (216-253 V). AS/NZS 4777.2 requires grid-connect inverters to disconnect when sustained voltage breaches 253 V (10-min average). Repeated trips = DNSP issue, not customer equipment fault.

## Task 1 - Recorder retention bump (DONE)
- Edited /config/configuration.yaml recorder block:
  - Added purge_keep_days: 30 (was default 10)
  - Added auto_purge: true, auto_repack: true (explicit)
- Backup written: /config/configuration.yaml.bak.1779704810
- check_config: clean
- DB sizing accepted: states table 1.4 GB today at 10-day retention; ~4.2 GB expected at 30-day retention; free space on /ssl is 83 GB.

## Task 2 - SQL sensors for grid voltage evidence (DONE)
Added to /config/configuration.yaml sql: block (queries statistics table directly so they reach back ~5 months without recorder bloat):
- sensor.brain4_volt_max_24h - peak grid voltage last 24 h
- sensor.brain4_volt_max_7d  - peak grid voltage last 7 days
- sensor.brain4_hours_over_253v_7d  - count of hours >253V last 7 days
- sensor.brain4_hours_over_253v_90d - count of hours >253V last 90 days

Post-restart values:
- brain4_volt_max_24h = 244.8 V
- brain4_volt_max_7d  = 246.5 V
- brain4_hours_over_253v_7d  = 0
- brain4_hours_over_253v_90d = 1  (2026-04-13 15:00 event)

## Task 3 - DNSP CSV evidence (DONE)
Exported from MariaDB statistics table to /tmp/brain4_dnsp_evidence/ and mirrored locally to docs/dnsp_evidence/:
- over_253v_hours.csv          - 14 hours (the case)
- close_to_limit_251v_hours.csv - 52 hours (close-to-limit context)
- daily_summary.csv             - 155 days
- README.md                     - cover document with headline numbers, AS4777/AS60038 references, requested DNSP action, escalation path

Headline: 14 hours above 253 V across 10 distinct days, peak hourly max 256.2 V, clustered 09:00-15:00 (LV feeder solar export rise).

## Activation
- HA Core restarted via sudo docker restart homeassistant.
- All four new SQL sensors confirmed populating from the recorder DB after restart.
- No regressions introduced to existing sql sensors (Electricity Price Avg 7 Days etc).
- Pre-existing unrelated errors (smartthings token, mammotion aliyun, withings enum) noted in startup log but not session-introduced.

## Next steps for user
1. Lodge DNSP voltage investigation request with Energex, attaching docs/dnsp_evidence/.
2. Add new SQL sensors to Brain v4 dashboard (top "grid health" card).
3. Watch counter.brain4_volt_minutes_above_253 accumulate prospective minute-resolution evidence.

## Files touched
- /config/configuration.yaml  (recorder block + 4 new sql sensors)
- /config/configuration.yaml.bak.1779704810 (pre-change backup)
Local workspace:
- ha/configuration.yaml  (mirror)
- docs/dnsp_evidence/over_253v_hours.csv
- docs/dnsp_evidence/close_to_limit_251v_hours.csv
- docs/dnsp_evidence/daily_summary.csv
- docs/dnsp_evidence/README.md