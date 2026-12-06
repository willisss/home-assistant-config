# Session log — Task 486 Phase B: sell gate 2 cutover (night floor + sell-relative refill point)

- **Timestamp:** 2026-11-16 14:06 AEST
- **AI-WRITE-SYNC:** quartz-heron-lattice-5172 (previous observed: flint-otter-gable-4407)
- **Work Item:** Azure Boards Task #486 (User Story #479, Feature #478)
- **Approval:** Rich, in session: "cut over." Decision record approved 2026-11-15.
- **Lane:** Production change. Owner: Brain4 economics (decision inputs). Actuator writer unchanged
  (Brain4 apply). No physical action requested or taken.

## Change

| File | Before md5 | After md5 | Backup |
|---|---|---|---|
| `config/packages/brain4_economics.yaml` | 25a2d9bc… (= patch base) | dd376199e70e66fe4517a968bff5c3c9 | `.brain4_economics.yaml.bak_pre486_20261116_1406` |
| `config/packages/brain4_sell_floor_shadow.yaml` | defa76a8… | 28b6e08bdc43d8eabf0967c835150570 | `.brain4_sell_floor_shadow.yaml.bak_pre486_20261116_1406` |

Economics: patch `docs/brain_v4/task486-phase-b-cutover.patch` (sell floor = night floor with day-bridge
fallback; sell-side risk gate uses the sell-relative replacement price with incumbent fallback;
`sensor.brain4_expected_replacement_price` untouched for ARB_BUY). Shadow package: header now says live
inputs; `feeds_decision: true` on reserve, floor, refill hours and replacement price; the risk and verdict
sensors stay comparison-only. `check_config` valid; template reload only; no Core restart.

## Verification at 14:07

floor 30 `night_floor` (= shadow 30.0; day bridge would be 30); risk False `sell_relative` (0.0803, bar
0.1713) = shadow; incumbent replacement 0.1583 unchanged; decision Self Use, data fresh, mode Self Use, SoC 44 %.

## Tonight (16 Nov) projection

SoC about 60 % at 17:00 if Solcast's remaining 8.4 kWh arrives. Floor once solar is gone (profile v2 p75,
or live overnight model if larger, + 1.5 kWh safety, + Fox min 5 %, + 10 % buffer): 17:00 54 %, 18:00 48 %,
19:00 onward 43 %. Expected sale about 5-6 kWh across the 25-33 c slots. Dawn on a p75 night about 19 %;
on the heaviest night of the last fortnight (12 Nov, 13 kWh from 19:00) about 11 %, above the 5 % Fox minimum.
Known residual: the 5-minute apply cadence can overshoot the floor by up to ~2 pp on a HARD_SELL.

## Stop condition and rollback

Dawn SoC under 15 % is a stop condition. Rollback:
```bash
sudo cp -p /config/packages/.brain4_economics.yaml.bak_pre486_20261116_1406 /config/packages/brain4_economics.yaml
sudo cp -p /config/packages/.brain4_sell_floor_shadow.yaml.bak_pre486_20261116_1406 /config/packages/brain4_sell_floor_shadow.yaml
# POST /core/api/services/template/reload
```
