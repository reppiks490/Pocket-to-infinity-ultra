# MFFU NinjaTrader sim test runbook — owner device

Updated: 2026-12-17; re-verified unchanged 2026-12-24. Status: **ALL EXECUTION STEPS BLOCKED — do not install yet.**
No live arming. No secrets in this file. Astra's repo paths are no-touch;
this runbook is Muse-maintained coordination only.

## Why blocked (verified 2026-12-17, re-verified 2026-12-24, read-only, reppiks490 only)

Nothing has moved since 2026-12-12T23:33:42Z (the only later touch is the
2026-12-18 PR #643 comment scoping the native F5 receipt to pinned blob
`a6f3f560...`, confirming candidate 2 below is stale for landed main).
Issue #515: open, 13 comments,
0/11 gates, latest verdict "NOT YET TESTED"
(https://github.com/reppiks490/Icarus/issues/515). PR #640 merged
2026-12-11T02:08:29Z (head `bac1648778ceb1e782e2992c0c018795f7b6e616`);
PR #643 merged 2026-12-11T20:26:05Z, dispatch still false, no admission
provider, no MFFU account connected. PR #641 open head `43222807c4db...`;
PR #652 open draft head `eea322d80c7d...`; PR #657 open draft head
`aebdcf30b2e6...` with 3 failing checks, installed AddOn differs, spool
helper absent, no native compile/load or firm practice-session proof.

Four competing candidates, no recorded pin-or-integrate decision:
1. Landed-main AddOn blob `9cddfd0c3b8338e00cee3e7c957c6e35a5bed505`
   (41,518 B; SDK-compiled only, never installed/Editor-compiled).
2. Dashboard download pin `997f2202...` / blob `a6f3f560...`
   (intermediate build; the only one with Editor F5 evidence — stale).
3. Local-only combined tree `d7b2827fd9de7225141b3c27ba99cd5dc24401ce`
   (no commit/push/merge, not remotely reproducible).
4. Draft PR #657 two-source pin `74bdfc09...` (draft, failing checks,
   current spool source has no captured compile result).

Installing any of these now risks proving superseded bytes — the same
stale-evidence trap already hit twice (`0361a10b -> a6f3f560 -> 9cddfd0c`).

### Unblock prerequisites (either one, recorded in #515 or #334)
- [ ] Integrated remote commit of the combined candidate + exact-head CI, or
- [ ] Explicit decision that a named blob/pin above is the release candidate.
Then: Astra/owner-PC installs + compiles that exact candidate; Muse logs
receipts against gates; Pepe reviews in #334 (review matrix
Muse+Legion+dot+Pepe, no single-agent approval).

## Prerequisites before any step below
- [ ] Unblock prerequisite above landed and linked here with commit/blob IDs.
- [ ] Record exact NinjaTrader Desktop build (8.1.8.x vs 8.1.9.x); 8.1.9
      changed Rithmic API to 13.7 and connection behavior — re-verify
      callbacks on the exact build used (see hidden_files/ninjatrader-watch.md).
- [ ] Global Simulation Mode ON (restricts order entry to Sim101/sim
      accounts): https://support.ninjatrader.com/s/article/Global-Simulation-Mode-NinjaTrader-Desktop?language=en_US
- [ ] Prop/eval connection in **Simulation mode, never Live**; Rithmic prop
      accounts are Desktop-only:
      https://support.ninjatrader.com/s/article/Prop-Firm-Connection-Guide?language=en_US
- [ ] Multi-Provider state recorded (disabling it removes local Sim101):
      https://support.ninjatrader.com/s/article/Transition-Off-Continuum
- [ ] Dispatch remains disabled until a separate owner-approved controlled
      build enables it; this runbook never arms live.
- [ ] Evidence folder ready: screenshots, journal export, readback receipts,
      each named with date + candidate blob short-hash.

## Step 1 — Install exact AddOn bytes (BLOCKED)
1. Download only from the pinned commit named in the unblock decision;
   record commit, blob ID, byte count.
2. Hash before install: `Get-FileHash -Algorithm SHA256 <file>` in
   PowerShell; compare character-for-character with the pinned SHA-256.
   Note line endings: LF vs CRLF changes the hash (already observed:
   27,997 B LF vs 28,478 B CRLF for an earlier blob) — hash the raw blob,
   not an editor-rewritten copy.
3. Import via Control Center > Tools > Import > NinjaScript (Editor ZIP),
   or place VS-built DLL in `Documents\NinjaTrader 8\bin\Custom` and
   restart NinjaTrader to reload:
   https://docs.ninjatrader.com/ninjascript/addon_development_overview
   https://docs.ninjatrader.com/ninjascript/best_practices
4. Verify no duplicate/older copy remains in bin\Custom; record installed
   file hash after install (must equal pinned hash).
Evidence: screenshot of import success, pre/post SHA-256 values, file
listing with sizes/dates. Pass: hashes identical. Fail/abort: any mismatch
— stop, do not compile, report in #515.

## Step 2 — Native NinjaScript compile (BLOCKED)
1. Control Center > New > NinjaScript Editor, right-click > Compile.
   Orange errors must be resolved first; NinjaTrader compiles all scripts
   together, so unrelated broken scripts can block this:
   https://vendor-support.ninjatrader.com/s/article/How-Can-I-Troubleshoot-Compile-Errors-when-Working-with-NinjaScript
2. Success = loading indicator gone, chime, zero errors. Launch the AddOn
   from the Control Center New menu; confirm it loads without exception.
Evidence: screenshot of clean compile + loaded AddOn, Desktop build number,
candidate blob. Pass: clean compile of the exact installed bytes (SDK-only
compile does NOT count). Abort: compile errors in candidate code — report,
do not patch Astra's paths.

## Step 3 — Simulation account pairing (BLOCKED)
1. Confirm account binding by exact account name; AddOn examples bind via
   `Account.All` lookup and subscribe to that instance's OrderUpdate /
   ExecutionUpdate, unsubscribing in Cleanup():
   https://docs.ninjatrader.com/ninjascript/account_class
   https://docs.ninjatrader.com/ninjascript/orderupdate
   https://docs.ninjatrader.com/ninjascript/executionupdate
2. Sim101 (local default sim) proves local lifecycle only; it does NOT
   satisfy the firm-issued MFFU practice-session gate (#515 verdict).
   Pair the MFFU-issued practice account in Simulation mode for that gate.
3. Fresh readback: balance, position (flat), working orders (none),
   timestamped. Stale snapshot = abort (see drills).
Evidence: screenshot of account selector + connection mode, readback
receipt with timestamp. Pass: exact named sim account, flat, fresh.

## Step 4 — Lifecycle proof (BLOCKED; dispatch disabled today)
Only in a controlled build with dispatch explicitly enabled by owner
approval, sim account only, minimum size, one instrument:
1. Submit limit order away from market -> expect OrderUpdate working state.
2. Change price/qty -> expect amended OrderUpdate, same order ID lineage.
3. Cancel -> expect cancelled state, no fill, flat.
4. Submit marketable order -> fill via ExecutionUpdate (fills/protective
   logic key off ExecutionUpdate, which fires after OrderUpdate:
   https://docs.ninjatrader.com/ninjascript/onexecutionupdate).
5. Protective stop/target placed from execution event; verify both working.
6. Flatten -> position zero, protective orders cancelled, journal rows
   reconcile with ledger readback.
Evidence per sub-step: timestamped screenshot + journal row + callback log
line with order/execution IDs. Pass: every state transition observed once,
ledger == readback. Abort: any missing/duplicate callback, wrong account,
or non-flat end state — flatten manually in sim, stop, report.

## Tabletop failure drills (paper first; live-sim only after Step 4 passes)
Each drill: expected fail-closed behavior + pass/fail check. Any drill
that produces a duplicate order, wrong-account order, or silent state
divergence is a FAIL and blocks further steps.

| Drill | Setup | Expected fail-closed behavior | Pass check |
|---|---|---|---|
| Disconnect mid-order | Working order, drop connection | No retry/resubmit on reconnect; state reconciled from fresh readback before any new order; captcha/agreement prompt (8.1.9) handled manually, never bypassed | Order state after reconnect matches broker/sim readback exactly; zero new orders sent |
| Duplicate retry | Same intent submitted twice (same idempotency key) | Second submission rejected/deduped, `duplicate` flagged in lifecycle JSON | Exactly one working order; journal shows one order ID |
| Partial fill | Order partially fills, remainder working | Protective orders sized to filled qty only; remainder tracked; flatten cancels remainder + closes filled part | Position qty == filled qty at all times; end state flat, no orphan protective orders |
| Stale account snapshot | Readback older than threshold / pre-disconnect snapshot | Dispatch refused until fresh readback; no order from stale balance/position | Refusal logged with snapshot age; order sent only after fresh readback |
| Wrong-account binding | AddOn bound to non-target account name (e.g. Live or other sim) | Hard refusal before submit; Global Simulation Mode blocks Live selection | Zero orders on wrong account; refusal names expected vs actual account |
| Restart with open position | Restart NinjaTrader with open sim position + protective orders | On load: position/protective state re-read, reconciled, no auto-resubmit, no auto-flatten without owner action | Post-restart readback == pre-restart journal; protective orders still working or explicitly reported missing |

## Rollback / abort criteria
- Abort immediately on: hash mismatch, compile error in candidate,
  wrong account, stale snapshot, duplicate order, missing callback,
  non-flat unexplained position, any Live-mode prompt.
- Rollback: cancel working orders, flatten sim position manually, disable
  AddOn, remove installed DLL/ZIP from bin\Custom, restart NinjaTrader,
  verify clean load; record hashes of removed files.
- Never "fix forward" by editing Astra's repo paths from the PC session;
  defects go to #515 with evidence, fix lands as a new pinned candidate,
  runbook restarts at Step 1.

## Gate mapping
Steps 1-4 map to hidden_files/gate-checklist.md sim gates (exact bytes,
real compile, pairing, lifecycle, protective/partials/disconnect/
duplicates, reconciliation). No gate is marked complete from synthetic,
SDK-only, ATI-path, or intermediate-blob evidence.
Next owner: Astra/owner-PC (pin-or-integrate + install/compile receipt);
dependency: unblock decision above. Muse re-checks weekly and reports
only when a step becomes executable or newly blocked.
