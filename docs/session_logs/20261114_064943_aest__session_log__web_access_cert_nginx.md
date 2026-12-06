# Session log — web access: expired cert + nginx 502

- **Timestamp:** 2026-11-14 06:49:43 AEST
- **AI-WRITE-SYNC:** cobalt-heron-lantern-3916 (previous observed marker: saffron-orbit-cedar-5821)
- **Work Item:** Azure Boards Task #467 — Diagnose HA web access failure (home.willisss.com)
- **Host/context:** Claude Code on Rich's Mac; live HA via `ssh ha` (192.168.1.9)
- **Scope:** Restore web access. Live add-on/certificate state only; no YAML edits.

## Baseline (read-only)

- `/ssl/fullchain.pem` (`*.willisss.com`) expired 2026-11-10 19:22:59 GMT; last renewed 2026-08-13. `core_letsencrypt` stopped; no renewal automation found.
- Live `/config/configuration.yaml` `http:` block is **active** (ssl_certificate/ssl_key, use_x_forwarded_for, trusted_proxies). Repo copy has it **commented out** → repo/live drift (not reconciled in this session).
- `core_nginx_proxy` had `use_ssl_backend: false` → plain-HTTP upstream to TLS-only :8123 → "upstream prematurely closed" → 502 for `https://home.willisss.com` (split DNS to 192.168.1.9).
- Cloudflared tunnel: `ha.willisss.com` 200; public `home.willisss.com` 530 (no tunnel route) — unchanged, by design question for Rich.

## Actions (approved by Rich in conversation)

1. Started `core_letsencrypt` once (DNS-01, Cloudflare). New cert notAfter 2027-02-11 19:42:58 GMT.
   - Attempted backup of expired cert to `/config/backups_storage/` failed silently (dir root-owned). No rollback value — cert was already expired.
2. Backed up nginx options to `/config/backups_web_access_20261114/nginx_proxy_options_pre.json`; set `use_ssl_backend: true` via Supervisor API (`ha apps` CLI has no options command).
3. `ha core check` passed; `ha core restart` (required to load new cert); `ha apps restart core_nginx_proxy`.

## Files touched

- Remote: `/ssl/fullchain.pem`, `/ssl/privkey.pem` (by add-on); nginx add-on options; `/config/backups_web_access_20261114/`; this log at `/config/docs/session_logs/`.
- Local: this log.

## Validation

- `https://<host>.willisss.com:8123` → 192.168.1.9, strict TLS: 200
- `https://home.willisss.com` (local nginx), strict TLS: 200
- `https://ha.willisss.com` via Cloudflare: 200
- nginx log clean after restart; no HTTP/SSL errors in core log.

## Rollback

- nginx: POST options from `nginx_proxy_options_pre.json` to Supervisor, restart add-on.

## Outcome

PASS_WITH_NOTES

## Next actions

- Automate cert renewal (e.g. monthly automation starting `core_letsencrypt`) — cert expires 2027-02-11.
- Reconcile repo `configuration.yaml` `http:` block with live (uncomment).
- Decide whether public `home.willisss.com` should route via the tunnel.
