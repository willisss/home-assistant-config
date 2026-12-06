# Jellyfin LAN HTTPS
Timestamp: 2026-09-10T20:16:01.778761+10:00
Host/context: Remote HA 192.168.1.9, UniFi 192.168.1.1, LAN workspace.
Scope: Enable https://jellyfin.willisss.com on the LAN as requested.
Actions: Added persistent nginx virtual host using existing wildcard certificate, WebSocket forwarding, no response buffering, LAN/container source allowlist. Validated nginx and gracefully reloaded. Created UniFi CNAME jellyfin.willisss.com -> home.willisss.com, record ID 6aa283230546faa6b1c63583. Existing short-name jellyfin record preserved.
Files touched: /share/nginx_proxy/jellyfin.conf; this remote log. No local repository files modified.
Validation: UniFi DNS resolves CNAME to 192.168.1.9. Jellyfin web index HTTP 200 with TLS validation. Normal DNS HTTPS request from LAN workspace returned HTTP 200 and Jellyfin 10.11.11 system info. nginx configuration test passed.
Failures/recovery: Default SSH system config permissions required explicit user config; sandbox network required escalation. HA CLI lacked token, so read-only Docker inspection used. First request immediately after nginx reload hit old worker; subsequent TLS checks passed. New DNS initially NXDOMAIN, subsequently resolved on UniFi and LAN workspace. HA container resolver still cached negative response at last check. Referenced remote REMOTE_ACTIVITY_LOG_PROTOCOL.md absent; existing local SESSION_LOG_PROTOCOL.md used.
Unrelated finding: home.willisss.com returned 502 because upstream port 8123 closed its response; nginx logs show same error before this session. Home proxy configuration unchanged.
Outcome: PASS_WITH_NOTES.
Next actions: Open https://jellyfin.willisss.com on a LAN client using UniFi DNS. Cached negative DNS may require expiry. Investigate existing HA HTTPS upstream separately if needed.
Rollback: Remove this Jellyfin nginx include, validate and reload nginx, and delete only UniFi DNS record 6aa283230546faa6b1c63583.
