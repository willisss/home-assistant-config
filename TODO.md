# Open items

- [ ] Set up an offsite HA backup (OneDrive): settings + add-on configs only. Leave out BirdNET-Go, Scrypted, the DB and media. Run daily, keep 7 copies, use an encryption key.
- [ ] Score Brain5 shadow against Brain4 (data since 2026-11-28). Brain5 runs as a local add-on; its source is not in this repo.
- [ ] PV2 string: peak fell from about 4.4 kW to 2.7 kW in Feb 2026 and hasn't recovered. Check it physically (shading, a panel or connector). PV3/PV4 inputs are unused.
- [ ] Brain5 cutover: see brain5/docs/CUTOVER.md (phase 0 is next). Brain4 cleanup: docs/brain_v4/RETIREMENT_PLAN.md (wave 1).
- [ ] Brain4: about 6% of decisions are rejected as `current_price_interval_invalid` (price-gap).
- [ ] Frigate: backyard ffmpeg crash loop around 03:21; hwaccel surface errors on other cameras.
- [ ] Zigbee adapter TCP reset seen 2026-12-04 21:27. Watch for a repeat.
- [ ] Check the deck / Cornford gate light logbook for automation-caused holds (AB#525 fix, 2026-12-05).
- [ ] Scratch scripts `scripts/{aud,aud2,day,dz,rh}.py` have a DB password / HA token written into them (gitignored). Delete them, or move the credentials to `.secrets/`.
