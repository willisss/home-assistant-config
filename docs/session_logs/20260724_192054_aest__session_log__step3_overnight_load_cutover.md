# Session Log — Step 3: overnight load model cutover (live)

1. **Timestamp (AEST):** see filename (20260724_192054)
2. **Host/context:** MacBook -> ssh `ha` (sudo) + supervisor-proxy REST + recorder DB + core-container python. Continuation of the same-day performance-report/dawn-gate-scoring session.
3. **Scope:** `config/packages/brain4_shadow.yaml` (`sensor.brain4_overnight_required_kwh`). Step 3 of the six-step cutover plan (plan file `logical-giggling-music.md`). Live decision-path change — Hold required for the duration of the edit.

---

## Session Sync Checklist (run first, per updated protocol)

- A) Repo identity: `~/HomeAssistant`, branch `main`, HEAD `26e300b` at session start. `git status` showed 20 modified/untracked files from earlier today (24 Jul) that were never committed, including `config/packages/brain4_apply.yaml` (grid cap 10->14kW, uncommitted) and doc-audit outputs. Diffed before touching anything; confirmed no overlap with this change's target file section.
- B/C) Canonical docs existence + README links: all present, pass.
- D) `/config/docs/session_logs/` confirmed on live host, latest 5 listed (today's grid-budget, EV-voltage-shadow and interface-contract sessions all present).
- E) Live baseline spot-check: `brain4_controller_armed` on, `brain4_shadow_mode` off, `arbitrage_brain_v2_apply_foxess_mode` absent (v2 retired, expected), `data_fresh` True, decision `Self Use`, reason coherent, bridge `SURPLUS`, `overnight_required_kwh` 7.95 (sane), friction 0.03 / haircut 25 (both correct post-restart values).
- Re-ran `scripts/sync-ha-down.sh` per runbook step 1 before trusting any doc.
- Baseline `python3 config/scripts/brain4_documentation_audit.py`: PASS, 61 helpers, 217 entity refs.

Failure policy would have stopped the session; none triggered.

## What changed

`sensor.brain4_overnight_required_kwh`'s load term repointed from
`house_overnight_energy_avg_7d_clamped × min(1, hours_until_dawn/10)` (sawtooth
mean, ~half the true nightly total by construction) to
`sensor.brain4_shadow_overnight_load` (Step 2's EV-decontaminated
median-hour-of-day profile), gated on `ev_subtracted == true` with an
unconditional fallback to the exact pre-cutover formula on any gate failure or
unavailable shadow. New `load_source` attribute added for observability
(`shadow_decontaminated` / `fallback_sawtooth_mean`). EV term, safety buffer
and `horizon_frac` untouched. Full rationale, gate-scoring evidence and
consumer-search detail in `docs/brain_v4/step3-overnight-load-cutover-design.md`
(new file, this session).

## Consumer search (protocol step 2)

`sensor.brain4_overnight_gap_kwh` (same file) -> Brain4 Decision/Reason twin
templates via `max(bridge_gap, overnight_gap)` / `driver` label (both consume
by entity state, no duplicated formula). `sensor.brain4_shadow_overnight_required_kwh`
(`brain4_load_shadow.yaml`) derives its EV term from this sensor's
`overnight_energy_kwh` attribute — kept meaningful post-cutover (reports
whichever load term is active), so the derivation still holds; the shadow is
now numerically redundant with live by construction (kept as a live
cross-check). `brain4_solar_sufficiency_shadow.py` only reads
`safety_buffer_kwh` from this sensor — unaffected. No dashboard cards reference
this entity directly (checked `core.entity_registry` grep pattern from the v2
retirement precedent). No other live `.yaml`/`.py` file references
`brain4_overnight_required_kwh` outside backups/archives.

## Pre-deploy validation

- Confirmed Step 2 gate live right now: `ev_subtracted: true`, `ratio_ok: true`
  (0.821-0.828), `matched_days_min: 6` (>=5 required) — both via the live
  shadow sensor's attributes and a direct `--as-of "2026-07-24 07:36:00"` run
  of `brain4_load_profile.py` in the core container.
- Dry-rendered the exact proposed Jinja against live data via the read-only
  `/api/template` endpoint (no state change) before editing any file:
  `NEW=10.03 load_source=shadow_decontaminated load_term=7.09 OLD=7.94` —
  confirmed gate resolves correctly and the arithmetic is sound.
- Checked immediate safety: at 91% SoC, `overnight_available_kwh` 32.4 kWh, so
  even the new (larger) required figure leaves `overnight_gap_kwh` deeply
  negative (SURPLUS) either way — zero mode-flip risk at deploy time.
- Local YAML parse validated with an `!include`-tolerant loader (via `uv run
  --with pyyaml`, since no local Python had pyyaml); confirmed the edited
  sensor block parses with all 4 expected attribute keys.

## Deployment

- Backed up live file: `/config/packages/brain4_shadow.yaml.bak_pre_step3_cutover_20260724_191540`.
- Set `input_select.brain4_manual_override` -> `Hold` (write gate closed,
  `fox_work_mode` froze at pre-existing `Self Use`) for the duration of the
  edit, per the plan's stated "cutover under verified-Self-Use -> Hold"
  posture.
- Pushed edited file to live (`sudo tee`), md5-verified local == live.
- `POST /api/config/core/check_config` -> `{"result":"valid"}`.
- `template.reload`.
- Restored `input_select.brain4_manual_override` -> `Auto`. Total time in
  Hold: ~90 s.

## Validation evidence (post-deploy)

- `sensor.brain4_overnight_required_kwh` = 9.81 kWh, `load_source:
  shadow_decontaminated`, `overnight_energy_kwh: 6.87` (was ~7.9-7.95 kWh
  pre-cutover at a slightly earlier moment; both numbers move continuously
  through the evening so this is not a precise delta, just confirms the new
  path is live and sane).
- `brain4_overnight_gap_kwh` -22.47, `brain4_bridge_gap_kwh` -30.05 — both
  deeply SURPLUS, consistent with the pre-deploy prediction.
- `brain4_decision` = `Self Use`, `brain4_reason` = `SELF_USE buy=0.32 sell=0.07
  soc=91 bridge=SURPLUS` — unchanged and coherent.
- `sensor.brain4_shadow_overnight_required_kwh` now reads 9.81 — identical to
  live, the expected post-cutover convergence (both now compute the same
  thing).
- `sudo docker logs homeassistant --since 5m` grepped for
  `error|exception` x `brain4|template|shadow`: zero hits.
- `brain4_documentation_audit.py` (read-only): PASS, 61 helpers, 217 entity
  refs — unchanged (no new entity was introduced; only a new dependency edge
  and one new attribute on an existing sensor).

## Documentation (protocol steps 5-6, done after live verification passed)

- `docs/brain_v4/CURRENT_STATE.md` §5/§5.1 rewritten: the overnight-load
  defect section is now framed as history/context for a shipped fix, with a
  pointer to the new design doc and to `load_source` as the live tell.
- New `docs/brain_v4/step3-overnight-load-cutover-design.md` — full
  rationale, gate-scoring evidence (including the retroactive dawn-scoring
  check from earlier this session), consumer search, deployment record, watch
  items, rollback.
- `python3 config/scripts/brain4_documentation_audit.py --write` (in repo):
  first run FAILED on canonical/mirror parity (`config/docs/brain_v4/
  CURRENT_STATE.md` not yet mirrored) — copied both new/changed docs into
  `config/docs/brain_v4/`, re-ran, PASS. `BRAIN4_INTERFACE.md` regenerated in
  both trees with zero diff (entity surface unaffected, as expected).
  Regenerated `BRAIN4_INTERFACE.md` pushed to the live host was unnecessary
  (no diff) but `CURRENT_STATE.md` and the new design doc were pushed
  (`sudo tee`) and md5-verified local == live for both.

## Related, unresolved from earlier this session (not part of this change)

While confirming Step 3's gate conditions, established that the plan's
"scheduled check `phaseb-dawn-scoring-gate` (24 Jul 07:45)" never actually ran
anywhere — no HA automation, cron entry, or script on the box matches it; no
local Claude Code cron job; no cloud Claude routine; and Codex (`~/.codex`,
which does hold a direct MCP connection to this live HA instance) has no
scheduling mechanism either — its "goals"/"agent_jobs" tables are empty and are
task-tracking features, not a scheduler. It was a plan-file description of an
intended check that was never wired to a real trigger by any tool. The scoring
was instead performed retroactively against recorder history this session (see
design doc). Separately, the repo still carries 20 modified/untracked files
from earlier today (grid budget bump, EV voltage shadow, interface contract
work) that were not committed — noted to Rich, not touched here beyond
reviewing the one relevant diff.

## Outcome

**PASS.** Step 3 is live, verified, and documented. Watch items and rollback
path recorded in the design doc.

## Next actions

- Watch `load_source` and work-mode flap rate over the next several nights,
  specifically whether the EV-plug-triggered near-zero gap hover (22 Jul
  pattern) recurs.
- Decide whether to commit the 20 pre-existing uncommitted files from earlier
  today plus this session's changes (repo hygiene — not done automatically per
  standing instruction to only commit when asked).
- Step 4 (ranked engine) soak clock continues, unaffected by this session;
  Steps 5/6 remain not started.
