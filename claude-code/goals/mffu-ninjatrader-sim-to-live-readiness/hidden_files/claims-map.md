# Claims map — reppiks490/icarus-owner-actions
Updated: 2026-12-11T15:21Z (first run, baseline). Source: github account 52796e9d0e2f4a70b3ce39227039c4f5, list_pull_requests/list_issues + get_files/get_diff on lane-relevant PRs.
Open: 34 PRs, 28 issues. Muse lanes: MFFU monitor/research (read-only), strategy intake discovery/ledger. Astra: PR #640 merged 2026-12-11, PR #641 open stacked (no-touch).

## Lane-adjacent claims (computed overlap)
| Claim | Claimant/session | Claimed paths/repos | State/expiry | Overlap verdict |
|---|---|---|---|---|
| PR #125 Claim isolated MFFU order gateway backend https://github.com/reppiks490/icarus-owner-actions/pull/125 | Codex codex-20261204-mffu-order-gateway | Icarus: icarus_engine/mffu_order_gateway.py, tests_engine/test_mffu_order_gateway.py | Draft, updated 2026-12-04T21:11Z, stale_after 120m → EXPIRED/stale | Conceptually MFFU/Astra-adjacent but isolated new files, explicitly disabled pending AddOn cooperation, no live arming. No Muse write planned there. No active collision; do not revive without re-claim. |
| PR #185 AURA replay recovery PLAN/WAITING https://github.com/reppiks490/icarus-owner-actions/pull/185 | ChatGPT chatgpt-20261210-aura-replay-pr639-ci-audit | Icarus: icarus_engine/ascendancy/aura_replay_stage.py, tests_engine/test_aura_replay_stage.py, docs/icarus/AURA_REPLAY_RECOVERY.md + 2 spec/plan docs; tracks Icarus PR #639 | Draft, updated 2026-12-10T15:33Z, stale_after 180m → stale WAITING | Strategy-intake evaluator-adjacent (ASCENDANCY/AURA) but Muse intake lane is discovery/ledger, not replay code. Known PR #639. No path collision. |
| PR #184 AURA merge/delivery WAITING https://github.com/reppiks490/icarus-owner-actions/pull/184 | ChatGPT chatgpt-20261210-aura-expansion-0a4241 | coordination event only (42 narrow targets retained, per body) | Draft, updated 2026-12-10T13:51Z | Same AURA workstream as #185; no Muse path overlap identified. |

## Other PLAN/CLAIM-titled open PRs (no lane overlap)
- #126 claim verify-runner session on Icarus (codebuff, 2026-12-05) — coordination events only in diff.
- #124 plan whole-fabric source integrity (codebuff, 2026-12-04, HANDOFF event present)
- #120 claim whole-federation capability index (codebuff, 2026-12-04, COMPLETE event; touches coordination/ACTIVE.md, collisions.json, index.json)
- #41 claim A200 to Pulse runtime admission (codex, 2026-10-16, stale)

## Remaining open PRs (coordination/docs, Oct–Dec, mostly draft/stale)
#180,179,171,150,88,87,86,85,84,83,81,80,79,78,77,76,75,74,73,72,71,46,44,43,42,28,7 — titles reviewed; none claim MFFU monitor, strategy-intake ledger, or Astra paths.

## Issues
28 open; latest activity #170 maintenance campaign (2026-12-11T14:54Z, index issue, not a claim), #133 board drift (2026-12-11T09:27Z). Rest are defects/convergence/checklist, no PLAN/CLAIM overlap.

## Silent scope expansion check
Diffs inspected for #185/#184/#125/#126/#124/#120: files match stated claim scope; no expansion into Muse/Pepe/Astra paths.

## 2026-12-12 check
No new PRs (34 open, max #185, latest PR update 2026-12-10). Issues #170/#133 updated 2026-12-12 (maintenance campaign index / board drift; board reports 0 collisions) — not claims/handoffs. Astra: Icarus PR #640 merged, #642 merged, #641 open (updated 2026-12-11T22:22Z). No overlap with Muse/Pepe lanes; lane-adjacent #125/#185/#184 unchanged stale.

## 2026-12-13 check
No new PRs (34 open, max #185, latest PR update 2026-12-10). Issues #170 (2026-12-13T14:59Z) / #133 (2026-12-13T14:28Z) updated — maintenance campaign index / board drift, not claims/handoffs. Astra footprint: Icarus #641 open (updated 2026-12-11), drafts #652/#657 unchanged since Dec 12; AURA #639 draft updated 2026-12-13T11:41Z (known workstream, intake discovery/ledger lane unaffected). No overlap with Muse/Pepe lanes; lane-adjacent #125/#185/#184 unchanged stale. No silent scope expansion (no claim PR changed).

## 2026-12-14 check
No new PRs (34 open, max #185, latest PR update 2026-12-10). Issues #170 (2026-12-14T14:59Z) / #133 (2026-12-14T09:59Z) updated — maintenance campaign index / board drift, not claims/handoffs. Astra footprint: Icarus #641 open (updated 2026-12-11), drafts #652/#657 unchanged since Dec 12; AURA #639 draft updated 2026-12-14T04:55Z (known workstream, intake discovery/ledger lane unaffected). No overlap with Muse/Pepe lanes; lane-adjacent #125/#185/#184 unchanged stale. No silent scope expansion (no claim PR changed).

## 2026-12-15 check
New PR #187 (draft, 2026-12-14T16:31Z) "Verify historical coordination boards before folding later events" — files: coordination_fabric/__init__.py, coordination_fabric/check.py, tests/test_coordination_check.py. Coordination-verifier work, not a PLAN/CLAIM on MFFU monitor/research, strategy intake, or Astra paths; no overlap. PR #184 updated 2026-12-14T16:55Z, diff still the single AURA WAITING event JSON — no silent scope expansion. Open: 35 PRs (max #187), 28 issues; #170 (2026-12-15T14:58Z) / #133 (2026-12-15T07:58Z) maintenance/board-drift only. Astra footprint per today's pr640 monitor watermark: #641/#652/#657 unchanged. Lane-adjacent #125/#185/#184 unchanged stale. No overlaps/handoffs.

## 2026-12-16 check
No new PRs (35 open, max #187, latest PR update 2026-12-14T16:55:56Z #184). Issues #170 (2026-12-16T14:56:57Z) / #133 (2026-12-16T14:27:07Z) updated — maintenance campaign index / board drift, not claims/handoffs. Lane-adjacent #125/#185/#184 unchanged stale; no silent scope expansion (no claim PR changed). Astra footprint unchanged per today's pr640/draft-stack monitors (#641/#652/#657, drafts 514/517/530/533/534/512). No overlaps/handoffs with Muse/Pepe lanes.

## 2026-12-17 check
No new PRs (35 open, max #187, latest PR update 2026-12-14T16:55:56Z #184). Issues #170 (2026-12-17T14:59:19Z) / #133 (2026-12-17T13:59:32Z) updated — maintenance campaign index / board drift, not claims/handoffs. Lane-adjacent #125/#185/#184 unchanged stale; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-18 check
No new PRs (35 open, max #187, latest PR update 2026-12-14T16:55:56Z #184; none updated since 2026-12-17T15:21:33Z watermark). Issues updated since watermark: #170 (2026-12-17T16:29:04Z, maintenance campaign index), #165 (2026-12-18T00:55:56Z, mission-register CI trigger defect), #133 (2026-12-18T14:57:04Z, coordination board drift) — none are PLAN/CLAIMs or handoffs. Lane-adjacent #125 (2026-12-04, expired), #185 (2026-12-10, stale WAITING), #184 (2026-12-14) unchanged; no silent scope expansion (no claim PR changed). Astra footprint unchanged per today's pr640/draft-stack monitors. No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-19 check
No new PRs (35 open, max #187). One PR updated since 2026-12-18T15:21:33Z watermark: #179 (2026-12-18T15:57:12Z, draft, archive-replay corruption rejection) — files verified coordination_fabric/inventory_archive.py + tests/test_inventory_archive.py only; not a PLAN/CLAIM, no MFFU/intake/Astra overlap, no silent scope expansion. Issues updated since watermark: #165 (2026-12-18T20:50:39Z, mission-register CI trigger defect), #133 (2026-12-19T13:29:36Z, coordination board drift) — neither a claim/handoff. Lane-adjacent #125 (expired), #185 (stale WAITING), #184 unchanged. Astra footprint unchanged per today's pr640/draft-stack monitors. No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-20 check
No new PRs (35 open, max #187, latest PR update 2026-12-18T15:57:12Z #179; none updated since 2026-12-19T15:21:33Z watermark). Issues: 28 open; only #133 updated since watermark (2026-12-20T03:28:15Z, coordination board drift) — not a PLAN/CLAIM or handoff. Lane-adjacent #125 (expired), #185 (stale WAITING), #184 unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-21 check
No new PRs/issues (35 open PRs, max #187, latest PR update 2026-12-18T15:57:12Z #179; 28 open issues, latest #133 2026-12-20T03:28:15Z; none updated since 2026-12-20T15:21:33Z watermark). Lane-adjacent #125 (expired), #185 (stale WAITING), #184 unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-22 check
No new PRs/issues (35 open PRs, max #187; 28 open issues, latest #133 2026-12-20T03:28:15Z). One PR updated since 2026-12-21T15:21:33Z watermark: lane-adjacent #184 (2026-12-22T02:56:09Z) — diff re-inspected, still the single AURA WAITING event JSON (42 narrow AURA targets in reppiks490/Icarus, head c87e8f2c), no new files/paths, no silent scope expansion, no MFFU/intake-ledger/Astra overlap. Lane-adjacent #125 (expired), #185 (stale WAITING) unchanged. No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-23 check
No new PRs/issues (35 open PRs, max #187, latest PR update 2026-12-22T02:56:09Z #184; 28 open issues, latest #133 2026-12-20T03:28:15Z; none updated since 2026-12-22T15:21:33Z watermark). Lane-adjacent #125 (expired, head 1b03bfdd), #185 (stale WAITING, head 28b75cff), #184 (head c87e8f2c) unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-24 check
No new PRs/issues (35 open PRs, max #187, latest PR update 2026-12-22T02:56:09Z #184; 28 open issues, latest #133 2026-12-20T03:28:15Z; none updated since 2026-12-23T15:21:33Z watermark). Lane-adjacent #125 (expired, head 1b03bfdd), #185 (stale WAITING, head 28b75cff), #184 (head c87e8f2c) unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-25 check
No new PRs/issues (35 open PRs, max #187, latest PR update 2026-12-22T02:56:09Z #184; 28 open issues, latest #133 2026-12-20T03:28:15Z; none updated since 2026-12-24T15:21:33Z watermark). Lane-adjacent #125 (expired, head 1b03bfdd), #185 (stale WAITING, head 28b75cff), #184 (head c87e8f2c) unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-26 check
No new PRs/issues (35 open PRs, max #187, latest PR update 2026-12-22T02:56:09Z #184; 28 open issues, latest #133 2026-12-20T03:28:15Z; none updated since 2026-12-25T15:21:33Z watermark). Lane-adjacent #125 (expired, head 1b03bfdd), #185 (stale WAITING, head 28b75cff), #184 (head c87e8f2c) unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-27 check
No new PRs/issues (35 open PRs, max #187, latest PR update 2026-12-22T02:56:09Z #184; 28 open issues, latest #133 2026-12-20T03:28:15Z; none updated since 2026-12-26T15:21:33Z watermark). Lane-adjacent #125 (expired, head 1b03bfdd), #185 (stale WAITING, head 28b75cff), #184 (head c87e8f2c) unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-28 check
No new PRs/issues (35 open PRs, max #187, latest PR update 2026-12-22T02:56:09Z #184; 28 open issues, latest #133 2026-12-20T03:28:15Z; none updated since 2026-12-27T15:21:33Z watermark). Lane-adjacent #125 (expired, head 1b03bfdd), #185 (stale WAITING, head 28b75cff), #184 (head c87e8f2c) unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.

## 2026-12-29 check
No new PRs/issues (35 open PRs, max #187, latest PR update 2026-12-22T02:56:09Z #184; 28 open issues, latest #133 2026-12-20T03:28:15Z; none updated since 2026-12-28T15:21:33Z watermark). Lane-adjacent #125 (expired, head 1b03bfdd), #185 (stale WAITING, head 28b75cff), #184 (head c87e8f2c) unchanged; no silent scope expansion (no claim PR changed). No overlaps/handoffs with Muse/Pepe lanes or Astra paths.
