# Session Log - Brain4.1 Tranche Cost-Basis, Shadow Phase 1 Deploy

- Timestamp: 2026-07-15 20:08:01 AEST
- Host/context: Local Mac (Claude Code, Opus 4.8), SSH to `ha`, HA REST API.
- Scope: Deploy Phase 1 (shadow) of the Brain4.1 tranche cost-basis feature
  per docs/brain_v4/brain4.1-tranche-cost-basis-design.md. Locked decisions:
  self-use = most-expensive-first, sell-bar = cheapest-tranche (NOT yet fed to
  decision — shadow only), spread/friction 3c/3c, JSON-file + Python engine,
  3–5 day shadow before any flip.

## What was deployed (purely additive — decision layer untouched)

- `/config/scripts/brain4_ledger.py` — dependency-free tranche engine. Owns
  the ledger; atomic writes (temp + os.replace). Charge → append parcel at
  grid_share*import + solar_share*forgone_feed_in. Discharge → cheapest-first
  if work mode in {Force Discharge, Feed-in First}, else most-expensive-first.
  Merge (0.5c eps, 20-tranche cap), SoC-magnitude reconcile (3 kWh threshold,
  proportional scaling), MAX_DELTA/MIN_DELTA guards. Inputs mirror the live
  cost-basis automation (SoC*capacity magnitude — consistent with the
  2026-07-15 counter-mismatch fix).
- `/config/packages/brain4_ledger.yaml` — shell_command `brain4_ledger_tick`
  (templated non-secret args), automation on the same 5-min + SoC-change
  cadence as the live cost-basis automation, `command_line` sensor
  `sensor.brain4_ledger` (reads the summary JSON), and template sensors
  `brain4_shadow_cheapest_cost` + `brain4_shadow_required_sell_price` (the
  would-be cheapest-tranche bar, with a `live_blended_bar` attribute for
  side-by-side comparison). NONE of these feed any decision.
- Ledger state: `/config/brain4_ledger.json` (git-ignored, runtime),
  summary: `/config/brain4_ledger_summary.json`.

## Testing

- `test_brain4_ledger.py` (31 checks) — derived quantities, sell/self-use
  attribution, spillover, merge (near-equal + cap), reconcile (+seed signal),
  full-tick charge (solar vs grid cost), self-use-preserves-cheap, big-jump
  guard, first-run seed. **All pass**, run locally before deploy AND from the
  repo layout after. Tests live at
  `docs/brain_v4/Ground-Up-Model/tests/test_brain4_ledger.py` (repo-only, not
  synced to host).
- CLI end-to-end smoke test (seed → cheap solar → grid charge → self-use
  discharge): confirmed self-use ate the 19c parcel first and fully preserved
  the 3c solar; blended basis tracked correctly throughout.

## Live validation

- `check_config` valid (package merged shell_command + command_line +
  template + automation cleanly).
- Seeded from live state: soc_kwh 30.57, blended 0.0781 → one tranche.
- `homeassistant.reload_all` registered everything WITHOUT a core restart:
  `sensor.brain4_ledger` (attrs present), `sensor.brain4_shadow_cheapest_cost`
  = 0.0781, `sensor.brain4_shadow_required_sell_price` = 0.1487 vs live blended
  bar 0.1488 (match expected with a single seed tranche), `shell_command.
  brain4_ledger_tick` registered, automation `on`.
- HA-driven tick confirmed the full loop: calling the shell_command service
  advanced the summary file (tranche_count 1→2 as ~0.5 kWh of solar was
  costed at the current 13c forgone feed-in) with no shell_command/engine
  errors in the container log.

## Shadow comparison plan (next 3–5 days)

Compare `sensor.brain4_shadow_required_sell_price` vs the live
`sensor.brain4_required_profitable_sell_price` across real charge/discharge
cycles. Confirm: (a) ledger reconciles to SoC and stays small (2–5 tranches);
(b) the daily self-clean actually clears expensive morning parcels by evening;
(c) the shadow bar drops below the live bar on days with cheap stored energy
(the intended win). Only then flip DECISION 2 (point the live break-even at
`cheapest_cost`) — a one-line Jinja change in brain4_apply.yaml, with the
replacement-risk gate kept intact.

## Files Touched

Remote: `/config/scripts/brain4_ledger.py`, `/config/packages/brain4_ledger.yaml`
(both new). Local repo: those via sync + `.gitignore`,
`docs/brain_v4/Ground-Up-Model/tests/test_brain4_ledger.py`,
`docs/brain_v4/brain4.1-tranche-cost-basis-design.md` (status), this log.

## Outcome

PASS — shadow engine live, tested, computing in parallel, zero decision-layer
impact.

## Next Actions

- Review shadow vs live sell bar in 3–5 days.
- MQTT credential rotation (still open).
- 48h Fox counter-bias check fires 2026-07-17 11:45.
