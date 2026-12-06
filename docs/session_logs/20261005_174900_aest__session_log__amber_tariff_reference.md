# Amber 96200 tariff reference

Timestamp: 2026-10-05 17:49 AEST
AI-WRITE-SYNC: quartz-kiwi-pelican-3816
Host/context: Home Assistant intended-state workspace; no live configuration changes.
Work Item: https://dev.azure.com/willisss/Home%20Assistant/_workitems/edit/420 (closed tariff assessment input collection)
Scope: Record the user-supplied 96200 network tariff schedule for future reference.

## Baseline

Observed predecessor marker `cedar-lilac-heron-9047` in the latest local
session log and commit `813d0b5`. Checked the new marker family against the
repository and all commit messages; no matches. Preserved the seven unrelated
pre-existing dirty/untracked paths. Read Work Item 420 and confirmed it covers
the live arbitrage configuration and Amber interval collection for tariff
assessment.

## Actions performed

- Added the supplied import, export, and daily network supply rates to
  `docs/amber-api.md` as a reference dated 2026-10-05.
- Marked the tariff effective dates as unspecified and advised checking the
  bill or contract before using the rates for calculations.
- Made no changes to Home Assistant configuration, live state, or Amber
  integration pricing.

## Files touched

- Local: `docs/amber-api.md`
- Local session record: `config/docs/session_logs/20261005_174900_aest__session_log__amber_tariff_reference.md`
- Live mirror: `/config/docs/session_logs/20261005_174900_aest__session_log__amber_tariff_reference.md`

## Validation evidence

- Reviewed the rendered diff and confirmed all supplied seasonal values and
  time windows are present, including the fixed 65.10 c/day charge.
- Confirmed the reference is documentation only; no configuration validation
  or component reload is applicable.
- Mirrored this session log to the live session-log path and verified its
  contents byte-for-byte.

## Outcome

PASS. Reference recorded. The tariff effective date/source document was not
provided, so the values are preserved as user-supplied reference data.

## Next actions

None. Reconfirm effective dates before relying on these rates for billing or
cost calculations.
