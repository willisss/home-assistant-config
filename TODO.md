# Open items

- [x] Offsite HA backup to OneDrive: daily, 7 copies, encrypted (key in Bitwarden). Done 2026-12-06.
- [ ] Score Brain5 shadow against Brain4 (data since 2026-11-28). Source is in `brain5/`; `sensor.brain5_vs_brain4` tracks agreement from 2026-12-06.
- [ ] From 2026-12-13: re-tune the solar correction after the Solcast site fix of 2026-12-06 (DC 6.615, AC 6.6, north, eff 0.85, installed 2019-08-21). Compare actual against the new forecast, then set Brain5 solar_scale (now 0.75) and Brain4 brain4_solar_haircut_pct (now 35) together.
- [x] Brain5 phase 0 exit check, closed 2026-12-14: usable 100%; flips since 0.1.7 were 12/28/12/6/7 per day (10–14 Dec), median block 23 min. Phase 1 started 2026-12-14 ~19:40 (controller=Brain5, canary 22:00–06:00).
- [ ] Brain5 phase 1: 3 nights (15–17 Dec) with no safety block, no grid import over the cap, and `decision_source` in the logbook. Then phase 2. A restart resets `input_select.brain_controller` to Brain4, so re-check it after any restart.
- [ ] Brain5 0.1.8, needed before phase 2 (all day): the 15-min hold failed on 11 Dec 15:16–15:46 (~12 Force Charge/Self Use changes, 1–6 min apart). Replay that hour; likely the young hold still needs the plan to charge inside the window. AB#520 still unproven.
- [x] Price-gap rejections (`current_price_interval_invalid`) are Brain5's, by design: it waits ≤62 s for Amber's post-boundary update. `sensor.brain5_mode_held` rides through them. Closed 2026-12-06.
- [ ] Frigate: backyard 03:21 crash loop did not recur (no backyard errors 5–6 Dec). New: front_door (135) and cornford_side (64) ffmpeg crashes 5 Dec 18:00–22:00 from RTSP timeouts on the Protect rtsps feed (192.168.1.1:7441), while Protect kept recording; 1 more on 6 Dec 15:39. Watch for a repeat. If it recurs, try the unencrypted rtspx:// on 7447 in go2rtc.
- [x] Zigbee adapter TCP reset 2026-12-04 21:27: reconnected in 53 s, no repeat through 2026-12-06. Closed.
- [x] Deck / Cornford gate lights after the AB#525 fix: 5 Dec evening the automation turned the lights on and off cleanly with no latched hold, and there was no overnight re-lighting. Closed 2026-12-06.
- [ ] 2026-12-07: TV soundbar (local API, packages/tv_soundbar_local.yaml): check overnight history for missed polls (`sensor.tv_soundbar_volume` blipped unavailable once at switch-off) and false on/off flips. Off→on test passed 2026-12-06.
- [x] Scratch scripts with credentials (`scripts/{aud,aud2,day,dz,rh}.py`) deleted 2026-12-06.
- [x] 2026-12-14: Zigbee outages on 11 Dec (14:48–19:45) and 14 Dec (05:59–06:10) followed coordinator firmware updates installed from HA (20261124→20261209→20261212). A flash wedges z2m until it restarts. Fixed: `automation.zigbee2mqtt_restart_after_coordinator_firmware_change` restarts z2m 60 s after the version changes. Closed.
