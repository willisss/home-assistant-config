# Session Log - Brain4 Bridge Price Gate and SoC Hysteresis Fix

- Timestamp: 2026-07-14 19:04:05 AEST
- Host/context: Local Mac (Claude Code) with SSH access to `ha` (192.168.1.9) and a
  user-supplied Home Assistant long-lived access token for REST API calls.
- Scope: Investigate reported "battery arbitrage not working efficiently" complaint,
  focused on Brain4 (the live-actuating controller) per user direction. Fix two
  concrete bugs found, sync the live host's config down into the local git repo
  (which had drifted significantly), and commit.

## Actions Performed

1. Ran the Session Sync Checklist (A-E): repo identity confirmed
   (`willisss/home-assistant-workspace`, branch `main`), canonical docs present,
   README links confirmed, `/config/docs/session_logs/` confirmed present with
   recent logs, live baseline spot-check captured (see below).
2. Pulled two weeks of `/config/brain4_logs/brain4_2026-07-*.csv` and analysed
   mode-change frequency and price-at-decision-time. Found:
   - 398 mode-change transitions over 13 days; ~30/day clustered in bursts of
     5-10 minute Force Charge <-> Self Use flapping whenever SoC hovered near 99%
     during near-zero midday pricing.
   - 88 of 334 Force Charge events occurred at import price > $0.20/kWh, including
     repeated $0.33-$0.40/kWh charging during 17:00-21:00 peak (~$20 over 13 days
     at prices > $0.20/kWh).
3. Located the actual live decision engine (not in the local repo at session start):
   `/config/packages/brain4_shadow.yaml`, `brain4_economics.yaml`, `brain4_apply.yaml`
   on the live host, superseding the stale copy in
   `docs/brain_v4/Ground-Up-Model/ha/brain4_shadow.yaml`.
4. Root-caused both bugs in `brain4_shadow.yaml`'s `Brain4 Decision` / `Brain4 Reason`
   templates:
   - `bridge_short and below_target -> Force Charge` had no price ceiling.
   - `aggressive_buy_ok`'s `soc < 99` cutoff had no hysteresis.
5. Patched both sensors (Decision and Reason) in a local copy, validated YAML
   parses, uploaded via `sudo tee` (SSH user `hassio` lacks direct write to
   `/config`; passwordless sudo is available), after taking a `sudo cp` backup:
   `config/packages/brain4_shadow.yaml.bak_pre_patch_20260714_185323`.
6. Validated via HA REST API:
   - `POST /api/config/core/check_config` -> `{"result":"valid","errors":null,"warnings":null}`
   - `POST /api/services/template/reload` -> success
   - Re-read `sensor.brain4_decision` / `sensor.brain4_reason` post-reload: both
     rendered correctly (`Self Use` / `SELF_USE buy=0.33 sell=0.08 soc=92
     bridge=SURPLUS`), no `unknown`/`unavailable`, no template errors in
     `/config/home-assistant.log`.
7. Ran `scripts/sync-ha-down.sh` (rsync, `--delete --delete-excluded`) to bring the
   local repo current with the live host. Local repo had drifted ~46 commits/one
   uncommitted local file behind; confirmed the one pre-existing uncommitted local
   diff (`config/automations.yaml`, a firmware-notification debounce edit) was a
   stale/superseded version of a change the live host had since evolved further,
   so overwriting it was safe.
8. **Security finding during pre-commit review**: found the zigbee2mqtt MQTT
   broker password (local-only `core-mosquitto`, "addons" user) committed in
   plaintext in git history since the first commit
   (`config/zigbee2mqtt/configuration_backup_v4.yaml`), plus present in several
   untracked backup files pulled down by the sync
   (`config/secrets.yaml.bak.p4`, `config/zigbee2mqtt/configuration.yaml.preSecrets.bak`,
   several `config/zigbee2mqtt/configuration.yaml.bak*`, and a fresh
   `config/backups_pinned_audit/post_session_abc_20260606_103851/esphome_secrets.yaml`
   that had never been committed before). Confirmed the GitHub remote
   (`willisss/home-assistant-workspace`) is **private**, so no public exposure.
   Excluded all of the above from this commit via new `.gitignore` patterns
   (`**/secrets.yaml.*`, `**/*secrets*.bak*`, `**/*preSecrets*`, `**/esphome_secrets.yaml`,
   plus a targeted exclusion for `config/zigbee2mqtt/configuration*.bak*`/`.pre_*`).
   Ran `git rm --cached` on the already-tracked `configuration_backup_v4.yaml`
   so it stops being carried forward (note: git detected this as a rename to
   `config/zigbee2mqtt/backups_pinned/zigbee2mqtt_configuration_20260604_pin_post_recovery.yaml`,
   which already carries the same pre-existing secret from prior commits — not a
   new exposure). **Did not rewrite git history or rotate the credential** —
   flagged to the user as a follow-up decision, not performed here.
   Note: I (the assistant) also made an operational mistake mid-session, printing
   the MQTT password unredacted in two tool-output diagnostic commands while
   checking file contents (macOS `sed` doesn't support `\s`, so a redaction regex
   silently failed). Disclosed to the user immediately.
9. Updated `docs/brain_v4/CURRENT_STATE.md` to reflect live-actuating status
   (previously stale, describing May 2026 shadow-mode state), the location of the
   real live packages, and today's patch.
10. Staged the full sync plus doc updates (474 files) after the above exclusions,
    minus the two known pre-existing historical secret exposures.

## Files Touched

Remote (`/config/` on `ha`):
- `packages/brain4_shadow.yaml` (patched; backup alongside it)

Local (this repo):
- `config/packages/brain4_shadow.yaml`, `brain4_economics.yaml`, `brain4_apply.yaml` (new, synced)
- `config/packages/brain4_shadow.yaml.bak_pre_patch_20260714_185323` (new)
- `docs/brain_v4/CURRENT_STATE.md` (rewritten)
- `.gitignore` (hardened against secret-bearing backup files)
- ~470 other files brought current by `scripts/sync-ha-down.sh` (accumulated drift,
  mostly HACS/custom_components version bumps, unrelated to brain4)

## Validation Evidence

- `check_config`: valid, no errors/warnings.
- `template.reload`: succeeded.
- `sensor.brain4_decision` / `sensor.brain4_reason` post-reload: correct, no errors.
- `git status`/`git diff --cached --name-only` reviewed for secret-bearing paths
  before staging; confirmed clean except the two flagged (excluded) cases.
- GitHub remote confirmed private via `gh repo view`.

## Outcome

PASS_WITH_NOTES — patch deployed and validated live; sync and docs updated;
one pre-existing (not newly introduced) security finding flagged for the user's
decision rather than resolved unilaterally.

## Next Actions

- Monitor `/config/brain4_logs/brain4_2026-07-15*.csv` onward for: (a) no more
  Force Charge above `brain4_buy_limit` during the bridge-shortfall branch, (b)
  reduced mode-change frequency near 99% SoC.
- User to decide on MQTT credential rotation and whether to pursue a git-history
  purge for the pre-existing exposure.
- User separately investigating alternative power/retail plans (flat export,
  free-import windows) — orthogonal to this fix.
