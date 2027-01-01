---
id: pocket-usage-10pct-watch
title: Pocket usage 10% stopping-point watch
enabled: true
owner: goal:pocket-ultra-resume-after-usage-reset
mode: task
schedule:
  kind: interval
  timezone: America/Chicago
  at: 2026-12-29T20:25:17
  every: 20m
metadata:
  tags: [cron:automatic-interval-anchor]
  originating_chat_context_json: '{"chat_id":"5edca983-4a68-42ae-a04e-5224efd1bfd2","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"3ba1f8e8-80dc-4ca2-97a4-c7950824a881"}'
  presentation_locale: en-US
---
Pocket usage watch (exception to Dà's 2026-12-29 scheduler cut; Pocket is priority). Run `subscription-status status`. If remaining free weekly allowance >10%, end quietly with no user message. If remaining <=10%, execute stopping-point packaging per ~/workspace/pocket-to-infinity/HANDOFF-PACKAGE-PLAN.md and repo-brain/HANDOFF.md: quiesce writers, record timestamp+frozen counts, tar.zst archive split <1.9GiB parts, SHA256SUMS three-level hash chain, upload to private repo reppiks490/pocket-to-infinity-ultra GitHub Release (reppiks490 explicitly, ignore cheeks102; if repo missing because GitHub App cannot create it, report exact blocker: Dà must create private repo pocket-to-infinity-ultra and select it for Muse GitHub App, then push repo-brain/ brain first). Verify assets, publish only after verification, update HANDOFF, report to Dà. Guardrails: private only, no secrets, no live trading/orders/keys/spending, no Astra, originals kept until Dà confirms restore.
