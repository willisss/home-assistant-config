# Open items

- [x] Offsite HA backup to OneDrive: daily, 7 copies, encrypted (key in Bitwarden). Done 2026-12-06.
- [ ] Score Brain5 shadow against Brain4 (data since 2026-11-28). Source is in `brain5/`; `sensor.brain5_vs_brain4` tracks agreement from 2026-12-06.
- [ ] From 2026-12-13: re-tune the solar correction after the Solcast site fix of 2026-12-06 (DC 6.615, AC 6.6, north, eff 0.85, installed 2019-08-21). Compare actual against the new forecast, then set Brain5 solar_scale (now 0.75) and Brain4 brain4_solar_haircut_pct (now 35) together.
- [ ] Brain5 phase 0 exit check, re-run 2026-12-11. 9 Dec: `binary_sensor.brain5_plan_usable` 100% over 48 h (pass), but `sensor.brain5_mode_held` flipped ~47/day under 0.1.6 (fail). 0.1.7 (hysteresis, live 2026-12-09 19:19) replays 9 Dec at 11 changes vs 67. Re-count flips since 0.1.7: expect ~10/day or fewer, in blocks of 10+ min. Then Rich decides phase 1. Apply wiring built 2026-12-09 (inert, controller=Brain4); hand over from the Brain5 Cutover dashboard. AB#520 still unproven. See brain5/docs/CUTOVER.md and RUNBOOK 0.1.7. Brain4 retirement wave 1 done; wave 2 after phase 2.
- [x] Price-gap rejections (`current_price_interval_invalid`) are Brain5's, by design: it waits ≤62 s for Amber's post-boundary update. `sensor.brain5_mode_held` rides through them. Closed 2026-12-06.
- [ ] Frigate: backyard 03:21 crash loop did not recur (no backyard errors 5–6 Dec). New: front_door (135) and cornford_side (64) ffmpeg crashes 5 Dec 18:00–22:00 from RTSP timeouts on the Protect rtsps feed (192.168.1.1:7441), while Protect kept recording; 1 more on 6 Dec 15:39. Watch for a repeat. If it recurs, try the unencrypted rtspx:// on 7447 in go2rtc.
- [x] Zigbee adapter TCP reset 2026-12-04 21:27: reconnected in 53 s, no repeat through 2026-12-06. Closed.
- [x] Deck / Cornford gate lights after the AB#525 fix: 5 Dec evening the automation turned the lights on and off cleanly with no latched hold, and there was no overnight re-lighting. Closed 2026-12-06.
- [ ] 2026-12-07: TV soundbar (local API, packages/tv_soundbar_local.yaml): check overnight history for missed polls (`sensor.tv_soundbar_volume` blipped unavailable once at switch-off) and false on/off flips. Off→on test passed 2026-12-06.
- [x] Scratch scripts with credentials (`scripts/{aud,aud2,day,dz,rh}.py`) deleted 2026-12-06.
