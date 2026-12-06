# Garage entry gate — retry verification

Timestamp: 2026-10-03 11:12 AEST
Host/context: Home Assistant /config; authoritative NUC workspace.
Scope: Finish interrupted overnight entry gate task with read-only verification.

Actions and evidence:
- Confirmed the earlier deployment is still present; no configuration or device changes made on this retry.
- Entry-session automation is enabled; helper is available and currently off.
- Local and live presence_model.yaml hashes match: c32159fafb123e7c56208e018032c131b70219ef2a4d6d5aa4ddb8b7d5bdd62a.
- Recorder 2026-10-02 22:00 through 2026-10-03 05:30 AEST: proposal changed to OFF_ENTRY_REQUIRED at 22:00:00.358; ceiling, bench and bikes circuits turned off by 22:00:00.482 and recorded no subsequent changes in the interval. Entry primer remained off.
- Previous deployment validation in this conversation: 12 rendered boundary/presence/hold/cap cases passed, opening/recovery exclusions passed, HA check_config exit 0, input_boolean/automation/template reloads succeeded.
- Interrupted formatting cleanup succeeded remotely; current local and live hashes confirm reconciliation. Earlier local export artifacts are no longer present.
- Local sandbox setup failed with a read-only filesystem error; explicit escalated execution allowed local verification. No unrelated work changed.

Files touched: this new session log in /config/docs/session_logs/ and local docs/session_logs/ only.
Outcome: PASS_WITH_NOTES. Overnight blocking observed; this check does not establish physical door-entry behavior or eliminate radar false detection outside the overnight window.
Next actions: Observe the next overnight door entry. No redeployment required.
