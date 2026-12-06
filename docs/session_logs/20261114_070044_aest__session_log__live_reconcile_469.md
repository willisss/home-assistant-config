# Session log — repo reconcile with live (live-newer only)

- **Timestamp:** see filename (AEST), 2026-11-14
- **AI-WRITE-SYNC:** slate-willow-compass-4471 (previous observed: teal-quarry-beacon-6182)
- **Work Item:** Azure Boards Task #469
- **Host/context:** Claude Code on Rich's Mac; live read via `ssh ha` (read-only — no live writes except this log)
- **Scope (approved by Rich):** copy live-newer config into the repo only. No live changes.

## Baseline
Hash comparison of all tracked `config/` files vs live. Differences in hand-maintained config:

| File | Direction | Action |
|---|---|---|
| configuration.yaml | live newer: `http:` block active (SSL + proxy) | taken from live |
| automations.yaml | live newer: `halloween_front_porch_trigger` (UI-added) | taken from live |
| templates.yaml | live newer: laundry dryer/washer classifier | taken from live |
| packages/brain4_load_shadow.yaml | live newer: startup refresh automation + comments | taken from live |
| scripts.yaml | live newer: `color_temp_kelvin: 6500`, thunder URL → ha.willisss.com | those hunks only |
| scripts.yaml | repo ahead: `test_bedroom_master_blind_gradual_open` | left as-is |
| packages/brain4_apply.yaml | repo ahead: cooldown counter + Force-Charge safety accounting (93daef0) | left as-is — needs battery-safety review |
| packages/brain4_shadow_scorecard.yaml | repo ahead: promoted-load / garage-light fields | left as-is |
| scripts/brain4_documentation_audit.py | repo ahead: one doc entry | left as-is |
| docs/START_HERE.md, brain_v4/OPERATING_RUNBOOK.md | live has "NUC authoritative" policy text conflicting with Azure contract | left as-is — policy decision |
| custom_components/* (~70 files) | HACS updates on live | out of scope (Rich chose live-newer config only) |

## Preserved
- Pre-existing uncommitted Alarmo work (automations.yaml, configuration.yaml boolean, docs/alarmo-behaviour.md, two alarmo packages) left unstaged and uncommitted. Note: both alarmo packages are already live; the automations.yaml Alarmo edit is NOT live — partial deployment for the owner to resolve.

## Validation
- All changed YAML parses (HA tags tolerated).
- Staged `configuration.yaml` and `automations.yaml` are byte-identical to live; templates.yaml and brain4_load_shadow.yaml identical to live.

## Outcome
PASS_WITH_NOTES

## Next actions
- Separate Work Item: brain4_apply repo-vs-live safety accounting review.
- Decide fate of repo-ahead scorecard/test-blind/doc-audit items.
- Resolve Git divergence: GitHub origin/main (5 commits not local), azure/main, local main.
- Resolve conflicting workspace policy (live START_HERE "NUC authoritative" vs Azure contract).
