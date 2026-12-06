# Session Log - Energex Site Visit, Supply-Side Voltage Logger Installed

Date: 2026-07-30 ~11:28 AEST
Agent: Claude Code (Mac)
Trigger: Rich reported Energex attended site this morning in response to the 29 Jul voltage complaint.

## Background
Continuation of the recurring sub-216.2V (AS 60038 statutory floor) grid voltage investigation. `fox_rvolt` long-term stats (22 Dec 2025 - 29 Jul 2026, 5155 hourly rows) showed 70 genuine hours below the floor, clustered 10:00-14:00, trending worse recently (sustained runs 19 May, 22 Jul, 23 May). Car logged a real `PCS_a053` fault (charge rate reduced, unexpected voltage drop) at 12:08pm 29 Jul during a 16->32A ramp. A live 32A test that evening under healthy voltage (241.6-243.2V) ran clean for 6 min, reinforcing "midday-specific supply dip" over "new-circuit wiring defect." Energex complaint lodged 29 Jul via online form, citing three dates (19 May 12-16h, 22 Jul 10-13h, 29 Jul 12-14h), ~5 business day response quoted.

## Event (no HA changes made this session)
Energex attended on-site 2026-07-30 and installed a power monitoring/logging device on the supply side (point of supply, upstream of the house) to independently capture voltage over time. This is a stronger evidentiary path than the existing `fox_rvolt`/car-side readings, which are inverter- and vehicle-side rather than true point-of-supply.

## Open items
1. Confirm logging duration and how results/data will be retrieved (Energex to advise, or follow up).
2. This on-site visit likely supersedes or runs in parallel with the ~5 Aug complaint-response follow-up already scheduled — don't let both threads go untracked.
3. When Energex's own logger data comes back, compare against the `fox_rvolt` clustering (10:00-14:00) already documented to see if it corroborates.

## Files touched
None (informational session, no config/YAML changes).

## Related
- Prior DNSP investigation: `docs/session_logs/20260525_204500_aest__session_log__dnsp_evidence_pack_and_recorder_hardening.md` (over-253V investigation, same DNSP=Energex, different fault direction - overvoltage not undervoltage).
- Live 32A charger install context: `docs/session_logs/20260728_144400_aest__session_log__ev_32a_dynamic_ceiling.md`.
