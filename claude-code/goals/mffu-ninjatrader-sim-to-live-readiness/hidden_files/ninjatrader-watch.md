# NinjaTrader platform watch — Icarus MFFU AddOn

## 2026-12-15 (baseline; no prior watch file)
Window reviewed: ~2026-09-16 to 2026-12-15, primary sources only.
Verdict: **No datable breaking AddOn/NinjaScript API change found.** 8.1.9 is the
current release-notes series; behavioral connection/Rithmic changes warrant
re-verification on the exact build used for Sim101 proof. Nothing found blocks
sim proof or changes a #515 gate. No Astra-path edits; no live arming.

### Sources / dates
- 8.1.9 release notes (primary page undated, no per-patch breakdown):
  https://static.ninjatrader.com/support/helpGuides/nt8/8_1_9.htm
- 8.1.9.3 exists as a minimum for Interactive Brokers adapter (support page,
  undated in text): https://support.ninjatrader.com/s/article/Connecting-to-Your-Interactive-Brokers-Account
- 8.1.9.1 reportedly released 2026-11-23 (forum user quoting support, item
  #60378 historical-data backfill on reconnect; not staff-confirmed, not in
  series notes): https://discourse.ninjatrader.com/t/i-have-lost-confidence-in-ninjatrader-data-issues-daily-now-23nov2026/8097/20
- AddOn/Account/OrderUpdate/ExecutionUpdate developer docs show Updated
  2026-09-24 (timestamp only, signatures unchanged):
  https://docs.ninjatrader.com/ninjascript/addon_development_overview
  https://docs.ninjatrader.com/ninjascript/account_class
  https://docs.ninjatrader.com/ninjascript/orderupdate
  https://docs.ninjatrader.com/ninjascript/executionupdate
- Continuum support ended 2026-03-31; removed from connections list in 8.1.9
  (#41392): https://support.ninjatrader.com/s/article/Transition-Off-Continuum
- Prop/sim standing guidance: prop eval = Simulation mode; Rithmic accounts
  Desktop-only: https://support.ninjatrader.com/s/article/Prop-Firm-Connection-Guide?language=en_US
- Install minimums still .NET Framework 4.8, Windows 11/Server 2016+:
  https://support.ninjatrader.com/s/article/NinjaTrader-Desktop-Installation-Guide?#MinimumRequirements

### Relevant changes mapped to AddOn surface
- Compile: VS2026 NinjaScript Editor launch support (#39404); AI Strategy
  Builder (#36304); standalone Price Line indicator removed (#50212, workspace
  reference risk only). No API/.NET break stated.
- Order/Execution/Position callbacks: Rithmic API 13.7 (#39524); Rithmic
  multi-account position-update drop fixed (#53460); Rithmic large-executions
  DB error fixed (#44944); order status unknown→correct now updates (#46160);
  in-flight execution close fix (#42372); Sim101 reset clears chart execution
  history (#45755). Behavioral — re-verify callback sequencing/reconciliation.
- Connection handling: NinjaTrader connection captcha during auto-reconnect
  (#41281, can block unattended reconnect), in-platform agreements (#39801),
  per-socket heartbeat (#53760), stuck-Connecting fix incl. Simulation
  (#53305), re-auth fixes; CQG/Continuum WebSocket reconnect (#54087).
- Account binding: tab-specific Chart Trader account/qty/ATM off by default
  (#47160); confirm-close prompt off by default, manual-only, automated
  cancels/flatten unaffected (#38620); server-side MIT orders on NinjaTrader
  connection fill with Desktop closed (#50225 — fill-timing assumption if MIT
  used); prop manual lockout (8.1.8 #41593, tooltip 8.1.9 #48397) cancels/
  flattens/blocks if triggered on prop sim account.
- No general forced-upgrade/minimum found for Rithmic/Tradovate/CQG (absence
  = not found in fetched primary pages; in-platform notices not visible).
  Tradovate: no mention in 8.1.9 notes.

### Sim runbook re-verification (when PC session resumes)
1. Record exact Desktop build (8.1.8.x vs 8.1.9.x) alongside AddOn hash.
2. Native Editor compile/load on that build.
3. Order/Execution/Position callback + ledger reconciliation, esp. if
   Rithmic-based (API 13.7).
4. Disconnect/reconnect drill incl. possible captcha/agreement prompts.
5. Confirm account binding: Simulation vs Live, Sim101 vs prop sim,
   Multi-Provider state; confirm no Continuum reference remains.
Next owner: Astra/Dà PC session for pin-or-integrate + Sim101 proof (unchanged);
Muse re-checks platform weekly. Dependency: #515 gates.

## 2026-12-22 (weekly check)
Window reviewed: 2026-12-15 to 2026-12-22, primary sources only, two parallel
legs (release notes; API/account-policy).
Verdict: **No new breaking AddOn/NinjaScript API, connection, or account-policy
change found.** 8.1.9 remains the newest release-notes series; nothing blocks
sim proof or changes a #515 gate. No Astra-path edits; no live arming; no
GitHub comment needed (no deliverable change to trigger).

### Sources / dates
- Help-guide index crawled 2026-12-22 lists 8.1.9, 8.1.8, 8.1.7… — no 8.1.10/8.2:
  https://static.ninjatrader.com/support/helpGuides/nt8/hmcontent.htm
- 8.1.9 notes page undated, no 8.1.9.x patch sub-headings, themes unchanged
  vs 2026-12-15 baseline (Rithmic API 13.7 #39524, multi-account position drop
  #53460, server-side MIT #50225, VS2026 Editor #39404, Continuum removal #41392):
  https://static.ninjatrader.com/support/helpGuides/nt8/8_1_9.htm
- IB guide still minimum 8.1.9.3 (pre-window): https://support.ninjatrader.com/s/article/Connecting-to-Your-Interactive-Brokers-Account
- Developer docs unchanged: AddOn overview + Account class Updated
  2026-09-24; OrderUpdate + ExecutionUpdate Updated 2026-07-02 (baseline
  correction: not 2026-09-24; still pre-window, signatures unchanged):
  https://docs.ninjatrader.com/ninjascript/addon_development_overview
  https://docs.ninjatrader.com/ninjascript/account_class
  https://docs.ninjatrader.com/ninjascript/orderupdate
  https://docs.ninjatrader.com/ninjascript/executionupdate
- Prop/connection policy unchanged (pages undated): prop eval = Simulation
  mode, Rithmic Desktop-only; Rithmic eval Multi-Provider, no two simultaneous
  Rithmic connections, OCO locally simulated (pre-existing bracket caveat);
  Tradovate eval = Simulation account type:
  https://support.ninjatrader.com/s/article/Prop-Firm-Connection-Guide?language=en_US
  https://support.ninjatrader.com/s/article/Connecting-To-Evaluation-Services-via-Rithmic-Connection
  https://support.ninjatrader.com/s/article/Connecting-To-Evaluation-Services-via-Tradovate-Connection
- Install minimums unchanged (.NET Framework 4.8, Windows 11/Server 2016+);
  no forced-upgrade/minimum-version notice found:
  https://support.ninjatrader.com/s/article/NinjaTrader-Desktop-Installation-Guide
- Staff forum announcements after 2026-12-15: not found (forum is
  community-driven, not staff-monitored per its FAQ; indexing may be stale,
  so absence is "not found via search," not proof none exists).
- Excluded as not MFFU-sim/AddOn relevant: W-8 recertification deadline
  2026-12-23 for some non-U.S. live brokerage customers; Demo (server-side)
  balance settings, explicitly not Sim101.

### AddOn surface mapping
- Compile / OrderUpdate / ExecutionUpdate callbacks / connection handling /
  account binding: all as 2026-12-15 baseline. No new re-verification steps;
  the 2026-12-15 sim runbook list stands unchanged.
Next owner: Astra/Dà PC session for pin-or-integrate + Sim101 proof (unchanged);
Muse re-checks platform weekly. Dependency: #515 gates.

## 2026-12-29 (weekly check)
Window reviewed: 2026-12-22 to 2026-12-29, primary sources only, two parallel
legs (release notes; API/account-policy).
Verdict: **No new breaking AddOn/NinjaScript API, connection, or account-policy
change found.** 8.1.9 remains newest release-notes series (no 8.1.10/8.2);
nothing blocks sim proof or changes a #515 gate. No Astra-path edits; no live
arming; no GitHub comment needed (no deliverable change to trigger).

### Sources / dates
- Help-guide index crawled 2026-12-29 lists 8.1.9 newest, no 8.1.10/8.2:
  https://static.ninjatrader.com/support/helpGuides/nt8/hmcontent.htm
- 8.1.9 notes undated, no patch sub-headings, themes unchanged vs baseline:
  https://static.ninjatrader.com/support/helpGuides/nt8/8_1_9.htm
- Secondary check 2026-12-28 still lists 8.1.9.3 latest (released Dec 9,
  pre-window): https://qmytrade.com/answers/update-ninjatrader-8/
- No 8.1.9.4, forced-upgrade, or new minimum-version notice found; staff forum
  announcements after 2026-12-22 not found via search (index may lag).
- Developer docs unchanged: AddOn overview + Account class Updated
  2026-09-24; OrderUpdate + ExecutionUpdate Updated 2026-07-02, signatures
  unchanged:
  https://docs.ninjatrader.com/ninjascript/addon_development_overview
  https://docs.ninjatrader.com/ninjascript/account_class
  https://docs.ninjatrader.com/ninjascript/orderupdate
  https://docs.ninjatrader.com/ninjascript/executionupdate
- Prop/connection policy unchanged: prop eval = Simulation, Rithmic
  Desktop-only, Rithmic eval Multi-Provider/no two simultaneous Rithmic/OCO
  locally simulated, Tradovate eval = Simulation:
  https://support.ninjatrader.com/s/article/Prop-Firm-Connection-Guide?language=en_US
  https://support.ninjatrader.com/s/article/Connecting-To-Evaluation-Services-via-Rithmic-Connection
  https://support.ninjatrader.com/s/article/Connecting-To-Evaluation-Services-via-Tradovate-Connection
- Install guide search metadata ~2026-12-23 update; minimums unchanged
  (.NET Framework 4.8, Windows 11/Server 2016+), edit content not determinable:
  https://support.ninjatrader.com/s/article/NinjaTrader-Desktop-Installation-Guide
- New non-breaking: Trade Copier open beta (Tradovate Web, prop eval/demo
  only, no NinjaScript/AddOn surface; caution: multiple copy services on same
  leader may duplicate orders — only if ever enabled alongside Icarus):
  https://support.ninjatrader.com/s/article/Trade-Copier
- Excluded: Partner API subscription endpoint updated 2026-12-24, not AddOn API.

### AddOn surface mapping
- Compile / OrderUpdate / ExecutionUpdate / connection / account binding: all
  as 2026-12-15 baseline. No new re-verification steps; 2026-12-15 sim
  runbook list stands. Coverage limits: undated 8.1.9 page cannot rule out a
  silent in-series patch; forum/support dates via search index only.
Next owner: Astra/Dà PC session for pin-or-integrate + Sim101 proof (unchanged);
Muse re-checks platform weekly. Dependency: #515 gates.
