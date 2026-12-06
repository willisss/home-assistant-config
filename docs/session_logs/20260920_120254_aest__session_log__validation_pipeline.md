# Session log — validate-only Azure Pipeline

- **Timestamp (AEST):** 2026-09-20 12:02:54
- **Work Item:** Task #391
- **AI-WRITE-SYNC:** topaz-wombat-keystone-5184

Added `azure-pipelines.validate.yml`: a manual-only offline workflow validation
pipeline. It has no triggers, deployment stage, service connection, persisted
credentials or Home Assistant access. It verifies the checked-out commit,
workflow integrity and offline tests, then publishes sanitised test evidence.

Local structural validation confirmed all required guardrails and no forbidden
deployment/HA markers. No Home Assistant configuration, service, device or
physical state changed.
