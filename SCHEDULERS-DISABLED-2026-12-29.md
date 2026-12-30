# Schedulers disabled 2026-12-29

Dà ordered 2026-12-29 ~20:10 CT: "Cut off all schedulers, the priority is the pocket to infinity and what we are doing right now"

Action: disabled (enabled=false, NOT deleted) all 24 non-system crons below. Re-enable exactly these with cron.update enabled=true when Dà says so.
In-flight run stopped: icarus-services-recovery run 7dbd9f4d-1f99-46fd-a073-5e9ed79dbce7.
Kept enabled: pocket-ultra-resume-after-reset (runonce 2026-12-30T17:40 America/Chicago).
System jobs left enabled (cannot be changed): feed-pulse-00..23, profile-image.
Already disabled before this action (academic intake lanes, not part of this cut): intake-breakout-orb, intake-carry-macro, intake-mean-reversion, intake-microstructure, intake-ml-signals, intake-momentum, intake-options-structures, intake-seasonality-calendar, intake-statarb-pairs, intake-volatility.

## Disabled in this action (24)
- heartbeat
- icarus-claims-collision-watch
- icarus-services-recovery
- intake-retail-chart-patterns
- intake-retail-crypto-systems
- intake-retail-futures-prop
- intake-retail-gap-scalping
- intake-retail-ict-smc
- intake-retail-options-income
- intake-retail-oscillators
- intake-retail-swing-setups
- intake-retail-trend-indicators
- intake-retail-vwap-volume
- mffu-builder-daily-loss-watch
- mffu-draft-stack-monitor
- mffu-pr640-515-monitor
- mffu-risk-gate-audit
- mffu-rules-research
- mffu-sim-runbook
- mffu-weekly-digest
- ninjatrader-platform-watch
- pepe-coordination-inbox
- pepe-legion-trigger-watch
- superpowers-meta-optimizer

Verified via cron.list after: all 24 enabled=false, pocket-ultra-resume-after-reset enabled=true, no refusals.
