# Final Pocket ULTRA preserved engineering handoff
All 20 Pocket schedulers are finished; no active schedules remain. The final reviewed local source is W85. This branch is review-only and does not merge or activate anything.

- HANDOFF.md: scope, evidence, and next steps.
- Pocket-ULTRA-complete-capsule.zip: deduplicated archive of all 15,430 accessible retained paths (74,649,166 logical bytes), including earlier source versions, synthetic prototypes, test logs, and review evidence. 30 logs have only private runtime identifiers redacted. No secrets or private vault data.
- CAPSULE-SHA256SUMS: exact capsule digest. RESTORE-SNAPSHOT.py validates exact bytes and restores the capsule into a fresh destination, without running archived code. Read the capsule manifest for every path hash, byte length and exclusion/redaction record.
- w85-source/: latest 419-file reviewed source tree, exact hashes in W85-SOURCE-PINS.json. Tested twice with 1,379 Python tests and 83 execution/refusal pairs; no live/native host acceptance.
- GITHUB-REVIEW-RESEARCH.md: prior public PR #384 engineering discussion, with external locators/private runtime identifiers omitted.
- SCHEDULER-ROSTER.json: lane mission summaries and verified completion status.

Earlier historical W73–79 exact review ZIPs were not recovered; W73 source reconstructed and W74–79 changes regenerated. All accessible retained artifacts are in the capsule; earlier remote packages and branches remain in GitHub. Actual private vault custody remains unverified. This is a backup and review handoff, not a completed production integration.
