# Session log — web cert auto-renewal

- **Timestamp:** see filename (AEST), 2026-11-14
- **AI-WRITE-SYNC:** teal-quarry-beacon-6182 (previous observed: cobalt-heron-lantern-3916)
- **Work Item:** Azure Boards Task #468 (follows #467)
- **Host/context:** Claude Code on Rich's Mac; live HA via `ssh ha`
- **Scope:** Add scheduled Let's Encrypt renewal + expiry monitoring. New package only.

## Baseline
- No scheduler for `core_letsencrypt`; cert renewed manually in #467 (valid to 2027-02-11).
- `/config/packages/web_access_cert_renewal.yaml` did not exist on live.

## Actions
- Added `config/packages/web_access_cert_renewal.yaml` (repo + live, identical):
  - `sensor.web_cert_days_remaining` (command_line, 6 h, reads /ssl/fullchain.pem).
  - `automation.web_cert_weekly_let_s_encrypt_renewal`: Mon 03:30 `hassio.app_start core_letsencrypt`; if days jump >7, `hassio.app_restart core_nginx_proxy` + notify Rich to restart Core (Core never restarted unattended).
  - `automation.web_cert_expiry_alert`: daily 09:00 if <21 days or unreadable → persistent + `notify.mobile_app_iphone17pro`.
- `ha core check` PASS; reloaded `command_line` and `automation` only (no restart).

## Validation
- Local YAML parse OK; `ha core check` OK.
- `sensor.web_cert_days_remaining` = 89 d; both automations `on`.
- Live file byte-identical to repo.

## Kill switch / rollback
- Disable either automation; to remove, delete the package and reload automation + command_line.

## Outcome
PASS

## Next actions
- First real renewal ~2027-01-12 (certbot 30-day window); confirm notification arrives.
