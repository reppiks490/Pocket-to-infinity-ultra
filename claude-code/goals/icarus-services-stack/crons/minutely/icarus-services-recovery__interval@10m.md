---
id: icarus-services-recovery
title: Icarus services recovery check
enabled: false
owner: goal:icarus-services-stack
mode: task
schedule:
  kind: interval
  timezone: America/Chicago
  at: 2026-12-10T17:20:32
  every: 10m
delivery:
  - chat_id: 4a399ef4-cc3b-4a9c-a3fc-dd85383751d1
metadata:
  tags: [cron:automatic-interval-anchor]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Recovery and alert check for Dà's Icarus services MVP at ~/workspace/icarus-services/ (collector, repo monitor, dashboard, worker; read-only GitHub, no live trading, no secrets). Runs every 10 minutes because VM updates kill the background daemon.

Each run:
1. Run ~/workspace/icarus-services/scripts/status.sh and check http://127.0.0.1:8765/health.
2. If the daemon is down or health component last_ok timestamps are stale (>25 minutes for collector/repo_monitor), run ~/workspace/icarus-services/scripts/start.sh, wait briefly, and re-verify /health shows fresh last_ok timestamps.
3. Read new rows from the alerts table in ~/workspace/icarus-services/state/icarus_services.sqlite3 beyond the watermark in ~/workspace/goals/icarus-services-stack/hidden_files/alert-watermark.txt (create the directory/file if missing; initialize watermark to the current max alert id without reporting old alerts on first run). Update the watermark after reading. Suppress routine heartbeat/automation commit alerts and Muse's own issue alerts. Dedupe repeated workflow failures by failing signature, not by calendar day (changed 2026-12-13: Dà was promised no bare daily repeats): relay a workflow failure only when its failing step/signature is new or has changed since last relayed, tracked in ~/workspace/goals/icarus-services-stack/hidden_files/reported-workflow-failures.txt. Known unchanged signatures already triaged and NOT to be re-relayed until they change or are fixed: databento-depth-research-context publish-guard refusal, cl-depth-sweep paid-sweep durability/cache-write-denied failure, provider-supplemental-collection verify-pytest failure. A workflow recovering (passing after failing) IS reportable once.
4. QUIET MODE (changed 2026-12-11 after ~50 routine restart messages overnight): a successful routine restart is NOT reportable — the VM kills the daemon between checks and recovery catching it is the expected cadence, not news. Do not message Dà for it and do not log a tracking activity for it. Report to Dà only if: (a) a restart FAILED or health is still stale after restart, (b) a genuinely new meaningful alert (new PR/issue from others, a workflow failure with a new/changed failing signature, or a known failing workflow recovering), or (c) a new daily paper profit value appeared. Keep any report brief with exact facts. Otherwise no chat report is wanted for this run.
5. Log a tracking activity entry only for a restart failure, a relayed new alert, or new paper profit — never for routine successful restarts.
