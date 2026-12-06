# Amber bill baseline and proposed tariff comparison reference

Timestamp: 2026-10-05 18:05 AEST
AI-WRITE-SYNC: violet-cedar-metric-6283
Host/context: Home Assistant intended-state workspace; user-provided Amber bills and email.
Work Item: https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/420 (tariff assessment inputs)
Scope: Distinguish the proposed 96200 tariff from current billed evidence and record the welcome-credit expiry.

## Baseline

Observed predecessor marker `quartz-kiwi-pelican-3816` in commit `df46235` and
its session log. Checked the new marker family against the repository and commit
history; no matches. Preserved all pre-existing unrelated worktree changes.
Read the latest bills and the user's forwarded Amber email. No personal account
number or NMI was copied into the repository.

## Actions performed

- Relabelled the 96200 schedule as a proposed alternative, not the active
  tariff.
- Added billed network usage rates, daily network and metering fees, export
  credits, and Amber subscription from the latest supplied bill (issued
  2026-10-02; billing period 2026-08-22 to 2026-09-21).
- Recorded that the bill shows peak usage in a period the proposed schedule
  describes as having no peak, and that the daily charges need a like-for-like
  check including metering.
- Recorded Amber's 2026-10-05 notice: the $10/month welcome/referral credit
  including GST ends after October 2026 and becomes $0/month from November.
- Made no Home Assistant configuration or live pricing changes.

## Files touched

- Local: `docs/amber-api.md`
- Local session record: `config/docs/session_logs/20261005_180528_aest__session_log__amber_bill_baseline.md`
- Live mirror: `/config/docs/session_logs/20261005_180528_aest__session_log__amber_bill_baseline.md`

## Validation evidence

- Reviewed bill charge pages visually and compared the extracted figures with
  the table in the reference.
- `git diff --check` passed.
- Mirrored the session log to the live session-log path and verified its
  contents byte-for-byte.

## Outcome

PASS_WITH_NOTES. The proposed schedule and bill baseline are separately
labelled. The candidate's effective dates, eligibility, metering treatment,
and complete forward charges remain unverified.

## Next actions

Compare the offer's complete terms against the billed baseline before deciding
whether the candidate is better. No deployment or Home Assistant pricing edit
was requested.
