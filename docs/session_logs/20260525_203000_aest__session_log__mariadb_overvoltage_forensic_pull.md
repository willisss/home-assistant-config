# Session Log - MariaDB Forensic Voltage Evidence Pull

Date: 2026-05-25 ~20:30 AEST
Agent: Brain v4 Codex (Windows VS)
Trigger: User asked whether MariaDB held deeper history than the HA /api/history endpoint had been returning. Approved read-only DB queries.

## Backend confirmed
- Recorder uses MariaDB add-on (core-mariadb), DSN read from secrets.yaml.
- mysql client available on HA OS; queries run via SSH from MBP/Win VM.

## Retention discovered
- statistics (hourly) sensor.fox_rvolt (metadata_id=362): 2025-12-22 19:00 -> 2026-05-25 19:00, 3694 rows
- statistics_short_term (5-min) sensor.fox_rvolt: 2026-05-15 04:15 -> 2026-05-25 20:10, 3068 rows
- states (raw) sensor.fox_rvolt: 2026-05-15 04:12 -> 2026-05-25 20:19, 71908 rows

Implication: hourly min/mean/max for grid voltage is preserved back ~5 months, which is exactly what was missing from the earlier /api/history forensic pull. Raw states + 5-min are only ~10 days (matches recorder default).

## Findings - over-voltage events (AS4777 limit 253 V)
14 hours across 10 distinct days with max > 253 V:

| Hour (local)       | min   | mean  | max   |
|--------------------|-------|-------|-------|
| 2026-01-06 11:00   | 240.0 | 247.6 | 255.2 |
| 2026-01-06 13:00   | 236.0 | 244.8 | 253.2 |
| 2026-01-09 10:00   | 236.1 | 244.9 | 254.1 |
| 2026-01-09 12:00   | 234.0 | 244.7 | 253.1 |
| 2026-01-14 10:00   | 236.1 | 246.0 | 255.6 |
| 2026-01-15 09:00   | 240.3 | 246.8 | 253.1 |
| 2026-01-15 10:00   | 240.2 | 247.1 | 256.2 |
| 2026-01-19 12:00   | 239.4 | 247.0 | 255.5 |
| 2026-01-20 10:00   | 234.3 | 245.4 | 253.5 |
| 2026-01-20 12:00   | 238.0 | 246.4 | 256.2 |
| 2026-01-21 12:00   | 233.5 | 243.7 | 253.4 |
| 2026-01-28 05:00   | 233.9 | 241.0 | 253.5 |
| 2026-02-04 15:00   | 238.6 | 244.4 | 254.1 |
| 2026-04-13 15:00   | 233.9 | 244.5 | 254.2 |

Hours >251 V (close-to-limit watch): 51 hours across Dec/Jan/Feb/Mar/Apr.

## Interpretation
- The Jan-Apr FoxESS fault entries with codes 1/26/27 (grid voltage/frequency/utility) now have a direct voltage match in the DB. Multiple events were genuine AS4777 over-voltage trips.
- Peak hourly max 256.2 V on 2026-01-15 10:00 and 2026-01-20 12:00, ~3.2 V above the AS4777 ceiling. Real one-second peaks were almost certainly higher (hourly aggregation smooths).
- Over-voltage clustering is overwhelmingly midday (09:00-15:00) - consistent with neighbourhood solar pushing the LV feeder voltage up.
- The 2026-05-23 grid-loss event still does NOT show as over-voltage in hourly stats (peak that day 245.1 V), so the prior conclusion stands for that specific outage - physical/upstream disconnect, not over-voltage.

## DNSP submission posture
Defensible evidence:
- 10 distinct over-voltage days, hourly aggregates (the conservative measurement) above 253 V.
- All concentrated in solar-export hours, suggesting LV feeder voltage rise - DNSP responsibility under AS4777 / NER.

## Data-quality artefact noted
Days like 2026-02-23/24/25/26, 2026-03-14/16, 2026-05-24 show min of ~6 V - sensor went unavailable/zero. These are gaps, not real lows. Exclude min < 50 V from any future reports.

## Recommendations going forward
1. Raise recorder retention for FoxESS voltage sensors only - keep raw states for 60-90 days so future events can be analysed second-by-second, not just hourly. Requires configuration.yaml change + recorder reload (NOT done this pass per user gate).
2. Keep the new counter.brain4_volt_minutes_above_253 running prospectively - minute-resolution evidence the hourly stats cannot give.
3. Export the table above to CSV when the DNSP complaint is filed.
4. Consider adding a sensor.brain4_volt_max_24h template pulling from statistics so the dashboard always shows the worst voltage of the last day.

## No writes performed
Read-only SELECT queries only. No schema or row changes.