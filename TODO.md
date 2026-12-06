# Open items

- [ ] Score Brain5 shadow against Brain4 (data since 2026-11-28). Brain5 runs as a local add-on; its source is not in this repo.
- [ ] Brain4: about 6% of decisions are rejected as `current_price_interval_invalid` (price-gap).
- [ ] Frigate: backyard ffmpeg crash loop around 03:21; hwaccel surface errors on other cameras.
- [ ] Zigbee adapter TCP reset seen 2026-12-04 21:27. Watch for a repeat.
- [ ] Check the deck / Cornford gate light logbook for automation-caused holds (AB#525 fix, 2026-12-05).
- [ ] Scratch scripts `scripts/{aud,aud2,day,dz,rh}.py` have a DB password / HA token written into them (gitignored). Delete them, or move the credentials to `.secrets/`.
- [ ] Clear out the old `*.bak*` / `*backup*` files in `/config` now that git keeps the history.
