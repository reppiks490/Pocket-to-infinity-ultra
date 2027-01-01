# MFFU NinjaTrader sim-to-live gate checklist
Updated: 2026-12-10 (initial, from recon). Evidence links required per gate.

## Sim gates
- [x] PR #640 package verification merged (2026-12-11T02:08:29Z, https://github.com/reppiks490/Icarus/pull/640)
- [ ] Exact AddOn bytes installed on owner PC
- [ ] Real NinjaScript compile in installed NinjaTrader
- [ ] Simulation account/plan paired exactly
- [ ] Dispatch gate enabled in controlled build (owner approval)
- [ ] Strategy intent seam (#514) wired through policy to command queue
- [ ] E2E lifecycle proof: submit/cancel/change/flatten
- [ ] Protective orders, partial fills, disconnect/restart, duplicate handling
- [ ] Strategy-ledger reconciliation true with fresh Simulation readback

## Live/eval gates (all sim gates plus)
- [ ] Exact MFFU plan/stage/size/variant agreement qualified from primary source
- [ ] Builder daily-loss conflict resolved (written MFFU clarification)
- [ ] Trailing drawdown / daily loss / session / news / margin verified
- [ ] Allowed products and automation policy confirmed current
- [ ] Dà explicit approval to arm live (never assumed)

Astra owns implementation paths; Muse/Pepe monitor, research, and audit only
until handoff via icarus-owner-actions claims.

## Evidence log
- 2026-12-10T22:56Z baseline check: PR #640 open, not merged, mergeable clean,
  head `bac1648778ceb1e782e2992c0c018795f7b6e616`, 33/33 check runs success
  (https://github.com/reppiks490/Icarus/pull/640). Superseding review comment
  confirms download blobs match head at pin `58e15938...` and explicitly notes
  no PC, installation, or Simulation evidence yet
  (https://github.com/reppiks490/Icarus/pull/640#issuecomment-7593753626).
  Issue #515 open, unchanged since 2026-12-04, all gates still unchecked
  (https://github.com/reppiks490/Icarus/issues/515). No gate marked complete.

- 2026-12-11T00:47:55Z check: PR #640 still open/not merged, head unchanged
  `bac1648778ceb1e782e2992c0c018795f7b6e616`, mergeable now `unstable`
  (5 listed check runs cancelled 2026-12-10T23:37Z; 25 listed success,
  total_count 38 with 30 listed) (https://github.com/reppiks490/Icarus/pull/640).
  New qualification handoff to owner-PC Sim101 session requesting installed
  AddOn hash, native NinjaScript compile, fresh Sim101 telemetry/lifecycle/
  reconciliation (https://github.com/reppiks490/Icarus/pull/640#issuecomment-7604070377)
  and independent verification citing historical Windows SDK compile receipt
  matched to same AddOn blob, synthetic loopback replay, and stacked PR #641
  (https://github.com/reppiks490/Icarus/pull/640#issuecomment-7604314117).
  Issue #515 new deployment/QA handoff, gates still unchecked
  (https://github.com/reppiks490/Icarus/issues/515#issuecomment-7604129876).
  Stacked PR #641 open/clean, 30/30 check runs success; its review comments
  report 8 Windows package/preflight tests passed, zero skips
  (https://github.com/reppiks490/Icarus/pull/641#issuecomment-7604506237).
  No installed-hash, native Editor compile/load, or Sim101 evidence yet;
  no gate marked complete, no live/funded route armed.

- 2026-12-11T06:48Z check: PR #640 MERGED 2026-12-11T02:08:29Z by reppiks490,
  head `bac1648778ceb1e782e2992c0c018795f7b6e616` into main, 8 files +555/-24,
  check runs 38 total = 33 success / 5 cancelled (each cancelled name also has
  a later success) / 0 failure (https://github.com/reppiks490/Icarus/pull/640).
  Gate "PR #640 package verification merged" marked complete; no other gate.
  PR body "88 focused tests" claim NOT verifiable from diff (8 new test
  functions; 24 total in 3 changed test files) — not repeated as verified.
  Comment 7604314117 edited 2026-12-11T05:26:59Z: PR #642 + owner record
  report owner-operated Sim101 practice fill/position readback on separate ATI
  path only; owner preflight reports installed AddOn vs reviewed repository
  hashes DIFFER; neither is native AddOn compile/load, MFFU callback, or
  Simulation qualification; no live/MFFU action taken
  (https://github.com/reppiks490/Icarus/pull/640#issuecomment-7604314117).
  Stacked PR #641 still open/clean/30-30 checks, base NOT retargeted to main;
  comment 7604635500 edited 2026-12-11T02:53:40Z requesting owner retarget +
  fresh CI (https://github.com/reppiks490/Icarus/pull/641#issuecomment-7604635500).
  Issue #515 unchanged since 2026-12-10T23:33:59Z, 11 comments, 0/11 gates
  checked (https://github.com/reppiks490/Icarus/issues/515). Next owner proof:
  installed-hash match + native Editor compile/load + scoped Sim101
  callback/reconciliation. No live arming.

- 2026-12-11T18:47:46Z check: PR #640 comment 7604314117 edited 2026-12-11T16:56:06Z with a
  correction superseding the installed-hash mismatch: reported installed
  SHA-256 matches the reviewed LF file exactly, mismatch was line endings
  only (https://github.com/reppiks490/Icarus/pull/640#issuecomment-7604314117).
  Independently verified via get_file_contents at pin
  `58e159383129b8b55669438df85f3a0af8e8fe06` (blob
  `0361a10bab115558ae7516cf51729a6d6d73737f`, same blob at landed #642 main
  `f4438cd469f84bbda754697435ca7a495abbc2ee`): 27,997 bytes, 481 LF,
  SHA-256 `f2b2c3f5a720f20f29cc4e5a1107f14d6ea097de0b6e764c8d658e9b64bcf6a6`;
  CRLF conversion = 28,478 bytes, SHA-256
  `d757cad724f7431bf5f31eda6bf5029896f85056afe7455141e218e5801a1783`, matching
  the comment's numbers exactly. Historic receipt only — not a fresh PC
  observation, layout/duplicate check, native Editor compile/load, or MFFU
  Simulation/callback proof. No reinstall indicated. PR #642 confirmed
  merged 2026-12-11T05:44:04Z (ATI practice receipts, separate path).
  PR #641 unchanged open/clean, base not retargeted. Issue #515 unchanged,
  11 comments, 0/11 gates. No gate marked complete; no live arming.
  Next owner proof: fresh read-only preflight with reviewed raw digest +
  native Editor compile/load + scoped Sim101 callback/reconciliation.

- 2026-12-11T21:52Z audit (3 legs: deployment/QA, execution, risk/compliance):
  PR #643 MERGED 2026-12-11T20:26:05Z, head `1d7023a4...`, 20 files +4329/-84,
  33/33 check runs success (incl. chunk/mffu, engine-windows); "459 tests"
  is PR-body-only, CI exposes no count (https://github.com/reppiks490/Icarus/pull/643).
  NO gate marked complete. Key stale-evidence finding: install + native
  NinjaScript Editor F5 compile evidence covers intermediate AddOn blob
  `a6f3f5602caf8e8eff526cec06502631cb8fafef` (35,791 B) only; the AddOn that
  landed on main is blob `9cddfd0c3b8338e00cee3e7c957c6e35a5bed505`
  (41,518 B, +210/-11 vs prior), which per merged docs/integrations/MFFU.md
  was only standalone SDK-compiled, explicitly not installed/loaded in
  NinjaTrader. Download pin still serves `a6f3f560...` per comment
  7604314117 edited 2026-12-11T21:48:14Z
  (https://github.com/reppiks490/Icarus/pull/640#issuecomment-7604314117).
  So "exact bytes installed" and "real compile" remain BLOCKED for current
  main (evidence now two blob-steps stale: 0361a10b -> a6f3f560 -> 9cddfd0c).
  Execution verified inactive in merged code: dispatch constant false
  (IcarusMffuBridge.cs:55), commands() returns [] / execution_authorized
  False, no admission provider, no account purchased/connected, no order
  dispatched, ledger reconciliation hard-False. Intent seam entry-only,
  flatten not in supported_operations. Risk/compliance: all BLOCKED,
  explicitly non-authorizing; Builder daily-loss conflict confirmed current
  (Builder 50K guide upd 2026-10-21 $1,000 soft-pause DLL vs payout overview
  upd 2026-12-03 "no daily loss limits on Builder"); Rapid DLL enforcement
  UNSPECIFIED blocker added by #642; news/margin/product/automation
  unqualified; fixture URIs in #643 tests are placeholders, not sources.
  PR #641 retargeted to main@53fae4c8 (updated 20:59:35Z) but its 30/30
  checks are stale (2026-12-10T23:37Z-12-11T00:03Z, pre-retarget/pre-#643);
  fresh CI not yet observed (https://github.com/reppiks490/Icarus/pull/641).
  Issue #515 unchanged, 11 comments, 0/11 gates. No live arming.
  Next owner proof: install exact `9cddfd0c...` bytes (or record decision
  retaining `a6f3f560...` pin as release candidate) + native Editor F5
  compile/DLL receipt + fresh Sim101 callback/reconciliation; fresh #641 CI.
  Next owner: Astra/owner-PC session (deliverable: install+compile receipt
  for landed blob; dependency: none) — coordination via #334.

- 2026-12-12T00:47:53Z check: PR #640 still closed/merged, 3 comments; comment 7604314117
  edited 2026-12-12T00:27:43Z adding (a) Dec 11 22:55Z #641 fresh
  current-base Windows fixtures passed on head `43222807` / candidate merge
  `4b000250` (8 named fixtures, zero skips; hosted proof only), and
  (b) Dec 12 00:02Z/00:27Z default-clone regression: ordinary
  `main --single-branch` clone of `53fae4c8` fails
  `test_mffu_downloads_include_hash_pinned_ninjatrader_preflight` with
  `git rev-parse` exit 128 because pinned commit
  `997f22029b648823a9bed4e0cd4de06183dbc7f0` object is missing locally;
  explicitly fetching it makes the assertion pass for all four blobs, and
  substituting main AddOn blob `9cddfd0c` for pinned `a6f3f560` still fails
  (negative control)
  (https://github.com/reppiks490/Icarus/pull/640#issuecomment-7604314117).
  Distribution/test prerequisite issue only — not broken download bytes,
  not native Editor/load/Simulation proof, no repin indicated.
  PR #641 open/clean on main, 30 listed check runs all success (total 31).
  Issue #515 unchanged, 11 comments, 0/11 gates. No gate marked complete;
  no Astra handoff; no live arming.
  Next owner: bootstrap/CI owner (provision reviewed pin before offline
  test, verify four blobs) + Astra/owner-PC (install+compile receipt for
  landed `9cddfd0c` blob); dependency: none for either.

- 2026-12-12T06:47:31Z check: Issue #515 new comment 7644158881 (2026-12-12T04:13:02Z)
  "Combined MFFU source qualification checkpoint"
  (https://github.com/reppiks490/Icarus/issues/515#issuecomment-7644158881):
  source/package slice only; actual current MFFU-issued NinjaTrader
  connection explicitly NOT YET TESTED, dispatch/execution authorization
  remain false. Combined candidate is a local immutable tree
  `d7b2827fd9de7225141b3c27ba99cd5dc24401ce` on base/head
  `e5696f3135a2e402c198c67c54eeb055b80123d9` plus 15 frozen paths — no
  commit/push/merge/deployment, explicitly not remotely reproducible, so
  claimed counts (558 MFFU / 100 bridge / 14 spool tests) and archive hashes
  are comment-only and NOT independently verified here. Reports an ack bug
  fix (`duplicate:false` omitted from lifecycle JSON), external SDK compile
  exit 0 (not Native Editor/load/session proof), and raw-blob ZIP packaging
  repair. Remaining gates restated: exact installed/loaded new AddOn+helper
  (installed AddOn older, helper absent), MFFU-issued practice session +
  fresh readback, account/program/rules/product/margin/news qualification,
  baseline + order/cancel/change reconciliation, integrated remote commit +
  exact-head CI. Issue #515 gates still 0/11 checked; PR #640 unchanged
  closed/merged (3 comments, updated 2026-12-12T00:27:43Z); PR #641
  unchanged open/clean head `43222807`. No gate marked complete, no Astra
  handoff, no live arming.
  Next owner: Astra/owner-PC (install+load exact new AddOn/helper, native
  compile, MFFU practice session readback; dependency: integrated remote
  commit for exact-head CI) + peer chats (whole-archive/native comparisons
  requested in comment).

- 2026-12-13T00:50Z check: Issue #515 new comment 7662068933
  (2026-12-12T23:33:42Z, 13 comments, gates still 0/11)
  (https://github.com/reppiks490/Icarus/issues/515#issuecomment-7662068933):
  independent audit of new draft PR #657 head `aebdcf30`
  (https://github.com/reppiks490/Icarus/pull/657, created 22:52Z, dispatch
  disabled); source-audit ZIP entries match pinned blobs, but current
  two-source project has no captured compile result (earlier SDK compile
  was an older MffuLifecycleSpool.cs), installed AddOn still differs,
  helper absent, no loaded-build or firm-issued MFFU practice-session
  proof; verdict remains NOT YET TESTED; Sim101 cannot satisfy the
  firm-session requirement; no installation/account action. Also new
  draft PR #652 (MFFU calendar/news-window contract, head `eea322d8`,
  https://github.com/reppiks490/Icarus/pull/652). PR #640 unchanged
  closed/merged (updated 2026-12-12T00:27:43Z, 3 comments); #641
  unchanged open/clean head `43222807`; #643 merged. Owner-actions
  cross-check: no new MFFU claim/handoff, all MFFU sessions stale in
  ACTIVE.md, no live claim for #515/#652/#657; Astra attribution not
  determinable (all authors reppiks490, codex/* branches). No gate
  marked complete, no Astra handoff, no pin-or-integrate decision,
  no live arming.
  Next owner: Astra/owner-PC (captured compile of current two-source
  project, synthetic replay rerun on #657 head, install/load exact
  AddOn+helper, firm-issued MFFU practice session readback; dependency:
  #657/#652 review + exact-head CI).

- 2026-12-14 MFFU rules research (baseline log created, 3 primary-source legs): no ambiguity resolved — Builder DLL conflict persists (Builder guides $1,000 soft-pause 50K vs payout overview upd 2026-12-03 "no DLL"), automation conditionally allowed but API/ATI/unattended NOT FOUND, MLL lock wording conflicts. New: Rapid intraday w/DLL variant + Rapid 50K new-purchase cap 4 mini/40 micro eff. 2026-12-08, Pro redesigned eff. 2026-11-23. No gate marked complete. Details: hidden_files/mffu-rules-log.md 2026-12-14 entry.

- 2026-12-17T20:12Z runbook check: sim-test-runbook.md authored (was missing)
  executable-grade with tabletop drills; verified read-only that nothing
  moved since 2026-12-12T23:33:42Z (#515 0/11, #640/#643 merged, #641 open,
  #652/#657 draft, #657 3 failing checks). No pin-or-integrate decision;
  all runbook steps remain BLOCKED. No gate marked complete, no live arming.

- 2026-12-18T18:47:35Z check: PR #640 unchanged closed/merged (updated
  2026-12-12T00:27:43Z, 3 comments); issue #515 unchanged open (updated
  2026-12-12T23:33:42Z, 13 comments, gates 0/11); #641 open head `43222807`,
  #652 open draft head `eea322d8`, #657 open draft head `aebdcf30`.
  New PR #643 comment 7847338353 (2026-12-18T16:55:45Z) scopes the exact
  native F5 receipt to pinned AddOn blob `a6f3f5602caf8e8eff526cec06502631cb8fafef`
  (at `997f22029b648823a9bed4e0cd4de06183dbc7f0`), explicitly not the checked-in
  blob at `53fae4c8` (`9cddfd0c3b8338e00cee3e7c957c6e35a5bed505`, not a
  line-ending variant); no pin change, installation, callback, lifecycle
  claim, or rerun requested
  (https://github.com/reppiks490/Icarus/pull/643#issuecomment-7847338353).
  Independently verified both blob SHAs via get_file_contents at those refs;
  short candidate ref `a2f66936` in the comment was not resolvable via that
  tool, so that leg is comment-only. This confirms the existing
  stale-evidence finding; no gate marked complete, no Astra handoff, no
  live arming. Next owner unchanged: package owner/Astra/owner-PC to select
  exact coherent package and bind a separate compile receipt to the
  checked-in blob if qualifying it (dependency: pin-or-integrate decision).

- 2026-12-18T21:50Z risk-gate audit: no change since 2026-12-18T18:47:35Z check.
  Issue #515 open, updated 2026-12-12T23:33:42Z, 13 comments, gates 0/11
  (https://github.com/reppiks490/Icarus/issues/515). PR #640 closed/merged
  head `bac1648778ce`, updated 2026-12-12T00:27:43Z; #643 closed/merged head
  `1d7023a46875`, latest comment 7847338353 (2026-12-18T16:55:45Z, F5 receipt
  scoped to pinned blob `a6f3f560`, not checked-in `9cddfd0c`); #641 open
  head `43222807c4db` mergeable_state blocked, updated 2026-12-11T22:22:01Z;
  #652 open draft head `eea322d80c7d`; #657 open draft head `aebdcf30b2e6`.
  All sim/live gates remain BLOCKED as previously evidenced (exact-bytes
  install, native compile of checked-in blob, firm-issued session, lifecycle,
  reconciliation, Builder daily-loss clarification, plan/rules qualification,
  Dà live-arming approval). No gate marked complete, no Astra handoff,
  no live arming. Next owner unchanged: Astra/owner-PC pin-or-integrate
  decision + install/compile receipt for exact blob, then firm practice
  session readback (dependency: that decision).
- 2026-12-21 MFFU rules research (3 primary-source legs): MATERIAL — Signature split add-ons 90/10 & 95/5 eff. 2026-12-17 (base 80/20, fee NOT FOUND); Signature now HyperProp+Tradovate per official guide (repo Hyperprop-only text stale; still no NinjaTrader); Studio Instant #004/#005 found (from 2026-12-09, HyperProp/Tradovate, baseline omission); Builder 100K/150K payout caps resolved $3,000/$4,500 per cycle. Builder DLL conflict, MLL lock wording, automation/API/ATI, copy boundary, Rapid sim cap/news, restricted-product names, agreement text all still unresolved. No gate marked complete. Details: hidden_files/mffu-rules-log.md 2026-12-21 entry.
- 2026-12-24T20:11Z runbook check: re-verified read-only, no movement —
  #515 open updated 2026-12-12T23:33:42Z, 13 comments, 0/11 gates; #640/#643
  merged (heads bac1648778ce / 1d7023a46875); #641 open/blocked head
  43222807c4db; #652 open draft head eea322d80c7d; #657 open draft/unstable
  head aebdcf30b2e6; owner-actions latest issue #133 updated 2026-12-20, no
  MFFU claim/handoff. No pin-or-integrate decision; runbook steps all remain
  BLOCKED, verification stamp updated. No gate marked complete, no live arming.
- 2026-12-25T21:50Z risk-gate audit: no gate change. Issue #515 open,
  updated 2026-12-12T23:33:42Z, 13 comments, 0/11 gates checked
  (https://github.com/reppiks490/Icarus/issues/515); search for MFFU
  issues/PRs updated >=2026-12-24 returned 0. PR #640/#643 merged
  (heads bac1648778ce / 1d7023a46875); #641 open/blocked head
  43222807c4db; #652 open draft head eea322d80c7d; #657 open draft/
  unstable head aebdcf30b2e6 — all unchanged. Checklist-coverage
  correction: draft PR #663 (stacked on #657, head c1501822b01a,
  updated 2026-12-16T15:13:38Z, 30/30 listed check runs success of
  34 total, https://github.com/reppiks490/Icarus/pull/663) and draft
  PR #645 (head ecdae1f03a65, updated 2026-12-12T04:12:48Z,
  https://github.com/reppiks490/Icarus/pull/645) were verified:
  #663 is hosted-Windows owner-alias/program-selection evidence only
  and explicitly claims no native installation, session, account
  qualification, or order authorization; #645 is fail-closed
  pre-purchase rules/defaults preserving execution and qualification
  blocks. Neither passes any gate; intent seam #514 remains draft.
  All sim/live gates remain BLOCKED (exact-bytes install, native
  compile of checked-in blob, firm-issued session, lifecycle,
  reconciliation, Builder daily-loss clarification, plan/rules
  qualification, Dà live-arming approval). No Astra handoff, no live
  arming. Next owner unchanged: Astra/owner-PC pin-or-integrate
  decision + install/compile receipt for exact blob, then firm
  practice session readback (dependency: that decision).
- 2026-12-28 MFFU rules research (3 primary-source legs): MATERIAL — Blue Row Desk live-transition regime for Sim Funded bought >=2026-12-23 (10th-payout invitation, reserve caps $1K/$2K/$3K/$4.5K, decline = 50% reserve + permanent Eval-to-Live-only) + new 2StepLive/1StepLive 50K plans; scope vs plan-specific live triggers, Signature/Studio eligibility, Eval-to-Live NinjaTrader support all NOT FOUND. Builder DLL, automation/API/ATI, agreement text, Rapid sim cap/news, restricted products still unresolved. No gate marked complete; live-qualification gate now also requires Blue Row purchase-date terms. Details: hidden_files/mffu-rules-log.md 2026-12-28 entry.
