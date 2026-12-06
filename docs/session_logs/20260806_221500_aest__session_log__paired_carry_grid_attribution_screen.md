# Session Log — Paired carry pre-build grid-attribution measurement screen

**AI-WRITE-SYNC:** `jarrah-osprey-plumbline-3517`

**Timestamp (AEST):** 2026-08-06 22:15:00
**Host/context:** local repository `/Users/rich/HomeAssistant` on `main`; live Home Assistant host `ha` (`192.168.1.9`), read-only
**Previous marker observed:** `viridian-tapir-lodestar-9174` from commit `d6a74fa` and `/config/docs/session_logs/20260806_205000_aest__session_log__paired_carry_design_v5_closeout_rereview.md`

## Scope

Execute and publish §13.3's pre-build direct grid-attributed volume screen — the
outstanding precondition of the v5 `PASS`. Measurement and documentation only. No
package, helper, script, entity, automation, decision path or actuator change; no
shadow implemented or deployed. All Recorder access `SELECT`-only.

## Result

Over the 19-day retained window (2026-07-18 → 2026-08-06), qualifying cheap
windows (import ≤ `brain4_buy_limit` $0.20) delivered ≥ 3.950 kWh of
**grid-attributed** battery charging **5 times** (contiguous-run reading) or
**9 times across 2 days** (single-interval reading). The total-charge proxy would
have reported 10 — **overstating by exactly 2×**, which is why §13.3 forbids
treating it as confirmable.

**End-to-end confirmable campaigns: 0.** All five qualifying runs occurred at
import prices of $0.17–0.19, setting the required sell bar at $0.253–0.276, and
none had a later feed-in within 24 h clearing it. 29 Jul missed by 0.6 c.

**Mechanism — structural, not sample size:** grid-attributed charging binned by
import price shows **0.0 kWh below $0.10/kWh** (0.0% of 134.9 kWh total) and only
2.9 kWh below $0.15; 57% occurred at $0.15–0.20 and 24% above $0.30. Cheap import
coincides with abundant solar, so in cheap slots the battery charges from solar
and `grid_share` collapses; it grid-charges when solar is poor and import is
expensive. The design's canonical ~5 c acquisition does not occur naturally here.

## Consequences recorded for decision

1. Phase A is observation-only (§11), so it can confirm only campaigns natural
   operation creates. At the observed distribution its two-confirmation gate
   yields zero regardless of duration — the five-to-seven-week estimate in §14 is
   superseded by a harder result.
2. The 49-of-100 value case priced a campaign that *buys* at the cheap slot, which
   only a controlled buy can produce. Pre-promotion evidence can therefore only be
   simulated via §13.2's as-known branch replay.
3. Suggested cheap amendment: let phase A exercise attribution/anchor/delivery on
   **any** qualifying ≥3.95 kWh grid-attributed charge regardless of sale
   eligibility — 5 events in 19 days, two confirmations in about a week — keeping
   the economic gate in replay and at promotion.
4. §14 pre-committed the response to this case: surface it for a separate
   position-size decision, do not weaken the lot or anchor contract. Nothing in
   the result argues for weakening either; the 4 kWh lot is comfortably delivered
   whenever grid charging happens at all.

## Evidence integrity

- Source rows: `fox_battery_charge` 13,170 raw / 13,135 parsed / 35 discarded;
  `fox_grid_consumption` 57,003 / 56,968 / 35; buy price 944 / 932 / 12.
- All 82 discards characterised as legitimate states (18 `unavailable` +
  17 `unknown` per power series, 12 `NULL` prices) — no silent zero coercion.
- Non-empty assertions on every series; 2.7 h skipped as data gaps (>300 s);
  99.8 h of active charging integrated.
- Timestamps extracted with `FROM_UNIXTIME(FLOOR(ts))`; the float-microsecond form
  is the defect that produced a spurious zero in the v4 review and is now design
  fixture 28.
- Attribution is exactly §3.2's incumbent `grid_share`. Per the design's own
  source note, `fox_grid_consumption` includes site load and therefore
  **over**-attributes — the figures are an upper bound and every conclusion
  strengthens under correction.

## Files touched

Local repository:

- `docs/brain_v4/paired-carry-grid-attribution-screen-20260806.md` (new)
- `config/docs/brain_v4/paired-carry-grid-attribution-screen-20260806.md` (new mirror)
- `config/docs/session_logs/20260806_221500_aest__session_log__paired_carry_grid_attribution_screen.md` (new mirror of this log)

Live host:

- `/config/docs/brain_v4/paired-carry-grid-attribution-screen-20260806.md` (new, documentation only)
- `/config/docs/session_logs/20260806_221500_aest__session_log__paired_carry_grid_attribution_screen.md` (new)

## Next actions

- Rich's decision: proceed on simulated-replay evidence only, adopt the phase-A
  decoupling in point 3, or shelve the build pending a different acquisition
  pathway.
- The bridge coverage redesign remains a hard dependency for any sell-path work
  regardless of which option is chosen.
- Design v5 remains `PASS`; this screen does not implicate its logic.
