# Session Log

- Timestamp (AEST): 2026-05-23 07:28:30 AEST
- Host/context: Local repo /Users/rich/HomeAssistant with live Home Assistant host via `ssh ha`
- Scope: Brain4 overnight performance review

## Actions performed
- Re-ran the startup sync checklist through sections A-E using the correct `ha` SSH alias.
- Confirmed the canonical remote session-log path exists and is readable.
- Captured a live Brain4 baseline spot-check before analysis.
- Queried overnight recorder history for Brain4 decision, reason, freshness interpretation, agreement with v2, and v2 decision rows.
- Resolved the earlier SSH auth failure as an alias mismatch (`ssh ha` works; raw `hassio@192.168.1.9` bypassed the configured identity).
- Wrote one new remote session log documenting the overnight review.

## Files touched
### Remote
- /config/docs/session_logs/20260523_072830_aest__session_log__brain_overnight_review.md (new)

### Local
- /private/tmp/20260523_072830_aest__session_log__brain_overnight_review.md (temporary helper file)

## Validation evidence
### Checklist baseline
- Remote log path check:
  - `/config/docs/session_logs/` exists
- Live baseline spot-check:
  - `automation.arbitrage_brain_v2_apply_foxess_mode = on`
  - `input_boolean.brain4_controller_armed = off`
  - `input_boolean.brain4_shadow_mode = off`
  - `sensor.brain4_data_fresh = True`
  - `sensor.brain4_decision = Force Charge`
  - `sensor.brain4_reason = BUY_SHADOW bridge=SHORT gap=12.16 buy=0.15`
  - `sensor.brain4_agrees_with_v2 = False`

### Overnight Brain4 read (from 2026-05-22 22:00 AEST onward)
- Brain4 decision summary:
  - `Force Charge` from `2026-05-22 22:00:30` to `2026-05-23 07:27:00`
  - count: `1241` recorder rows
- Latest overnight reason samples stayed in the same family:
  - `BUY_SHADOW bridge=SHORT gap=8.73 buy=0.21` at the start of the window
  - rising to around `BUY_SHADOW bridge=SHORT gap=12.15-12.18 buy=0.15` by `07:25-07:28`
- Latest live view at review time:
  - `sensor.brain4_bridge_gap_kwh = 12.16`
  - `sensor.brain4_import_price = 0.15`
  - `sensor.brain4_decision = Force Charge`

### Interpretation notes
- A naive overnight `sensor.brain4_data_fresh` summary query was misleading because recorder only stores state changes for that entity.
- The latest recorder rows for `sensor.brain4_data_fresh` show the last recorded transition was back to `True` on `2026-05-22 21:56:56`, and there were no later recorded freshness flips.
- Upstream freshness inputs (`sensor.fox_rpower`, `sensor.fox_home_load_power`) were updating every ~10 seconds around wake-up, consistent with Brain4 remaining fresh.
- Because the overnight reason strings remained `BUY_SHADOW ...` instead of `SAFE_HOLD ...`, the overnight advisory posture is consistent with Brain4 being fresh through the night.

### Comparison with v2
- Latest recorded `sensor.arbitrage_brain_v2_decision` row is:
  - `Self Use` at `2026-05-22 21:56:55`
- No newer overnight v2 decision rows were recorded.
- Brain4 therefore disagreed with the last known v2 posture throughout the overnight window:
  - Brain4: `Force Charge`
  - v2 last known: `Self Use`

### Repo status
- `## main...origin/main [ahead 2]`

## Outcome
- PASS_WITH_NOTES

## Next actions
- If you want the doc baseline and yesterday closeout available elsewhere, push the two local commits currently ahead of origin.
- For brain tuning, the next useful question is whether the overnight `Force Charge` stance was economically right, not whether it was coherent; it was coherent.
- A later review should inspect whether `sensor.arbitrage_brain_v2_decision` is simply sparse-by-design or needs explicit overnight observability, because it offered no fresh overnight comparison points.
