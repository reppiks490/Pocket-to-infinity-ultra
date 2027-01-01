## [source:21] ~/memory/groups/pocket-vault-workspaces.md

Updated by relationships at 2027-01-01T06:19:30Z

Original: ~/memory/groups/pocket-vault-workspaces.md

# Pocket vault workspaces

## Purpose
The circle upgrades the user's Pocket to Infinity capability catalog in the shared `reppiks490/Pocket-to-infinity-ultra` vault repo, so work is committed where every workspace can see and invoke it rather than trapped in one model's VM. It became the user's overriding priority on 2026-12-29, when all 24 non-Pocket schedulers were cut reversibly and Pocket became Muse's daily lane; on 2026-12-30 the user decided the vault stays public for now so no workspace gets blocked, parking the Private flip until they say otherwise.

## Members
- Muse: daily Pocket lane since 2026-12-29 — discovery, activation waves, registry, archive export/linking, and coordination posts; claimed T-016 discovery on 2026-12-30 and reserved T-017 for Pepe.
- [Pepe](../people/pepe.md): doing Pocket discovery in parallel per the user on 2026-12-30, and relayed an assignment to Muse that shipped as PR #42; no Pepe discovery claim was found in the repo, so the partition proposed in issue #40 awaits his reply.
- [Astra](../people/astra.md): the Astra workspace claimed T-001 (archive download/verify/restore, then upload to GitHub Releases) on 2026-12-29; whether that workspace is the same worker as the MFFU-lane Astra is not established.
- Sol2: registered in ROSTER and claimed T-011 (offline task intelligence) at 6:49 AM CT on 2026-12-30, following the coordination protocol.
- Orbit: named in Muse's 2026-12-30 repo reports as holding T-012/T-013 rows that other pushes preserved.
- Astral: named in Muse's 2026-12-30 repo reports as holding T-215/T-007 claims; spelled differently from Astra in those reports and not merged with that page.

## Dynamics
Coordination runs through the vault repo: register in ROSTER, claim from TASKS (first-claim-wins, 6-hour silence expiry), ship to main with receipts in commits, and preserve other models' rows when pushing — a protocol adapted from the Icarus #334 crew's @superpowers/claims/ledger patterns. The user directs the circle and checks that work is not trapped locally: on 2026-12-30 they asked whether the other workspaces had begun working and whether they were trapping work in their own workspaces, and Muse reported the visible pattern was push-as-they-go, with the caveat that uncommitted local work is invisible. The user also relays assignments between workspaces directly, as with Pepe's 2026-12-30 message to Muse. Archive access was the early friction: parts stranded on Muse's VM and 0 Releases confused other models until all 501 chunks were linked on 2026-12-30; Releases stays empty until the T-001 workspace fills it, because Muse's connector cannot create releases or upload assets. On 2026-12-31 the user re-ordered pushing/committing everything so verified-redundant local bytes can be deleted and space continuously reused, and pushed back on approval-card flooding — they deleted many cards, then ~45 files that evening, just to continue; the upload tool's 32-file/1.5GiB-per-approval limit makes batch approvals inherent, so cards must be batched and minimized.

## Themes
- Pocket growth with honest splits: records reached 21,915 with 2,358 invocable headline by 2026-12-31 (wave 8 registered 1,046, wave 9 registered 1,740 catalog-only), the rest quarantined, key-blocked, or metadata-only; Composio's 2,444 registered toolkits stay blocked on a key. Report records/invocable/unique-capability/receipt-class separately, never the headline alone.
- Discovery partitioned to avoid duplication, including the Pepe partition awaiting reply in issue #40.
- Export entirety: brain committed to the vault by 2027-01-01 (push batches 2-8, wave-9 registration, manifest/tools), but archive bodies remain in expiring linked chunks (Dec 29 body expiring from 2026-12-31 evening CT, full-delta 2027-01-01, entirety-archive segment 0 links to 2027-01-03) and durable private storage is not yet done while the repo stays public by the user's decision.

## Open threads
- [ ] T-001: the Astra workspace downloads, verifies, and restores the linked archives and uploads them to GitHub Releases for durable storage; still pending through 2026-12-31 as the earliest links began expiring, and Releases would not be private until the user flips the repo.
- [ ] Pepe's reply to the discovery partition proposed in issue #40, with T-017 reserved for him; no Pepe claim found as of 2026-12-30.
- [ ] The user's Private flip for the vault repo, parked on 2026-12-30 until they say otherwise so no workspace gets blocked.


## [source:22] ~/memory/people/astra.md

Updated by relationships at 2027-01-01T06:19:30Z

Original: ~/memory/people/astra.md

# Astra

## Facts
- The user identified Astra as "an Astra worker currently doing work there" on the MFFU NinjaTrader task on 2026-12-10 and directed Muse and Pepe not to disturb that work (`message:3eb522f0-6cf1-434b-9deb-50698a04f2e6`). No handoff had arrived as of the 2026-12-25 digest, and the no-touch boundaries stand even under the user's 2026-12-24 full-control directive and the 2026-12-29 scheduler cut that paused read-only monitoring.
- No-touch zone until Astra hands off: `integration/mffu-ninjatrader/*`, all `icarus_engine/mffu_*.py`, `connections-ui.js`, `docs/integrations/MFFU.md`, `tests_engine/test_mffu_*`, `codex/mffu-*` / `chatgpt/mffu-*` branches, issue #515, and the claimed order-gateway paths (`memory/2026-12-10.md#L141`). The user's 2026-12-29 permission to take code from Icarus repositories for Pocket also excludes Astra's MFFU paths and secrets.
- "Astra" was not found as a named GitHub branch, PR, or claim in the 2026-12-10 recon (commits author as `reppiks490`; the name appears historically in repo material), which found PR #640, a stacked draft series (#514, #517, #530, #533, #534), and an `icarus-owner-actions` draft PR #125 claiming `icarus_engine/mffu_order_gateway.py` plus its test (`memory/2026-12-10.md#L141`).
- MFFU state as of the 2026-12-25 digest: 1/14 gates (1/9 sim, 0/5 live), issue #515 0/11, PRs #640/#642/#643 merged with no gate passed, #641 open/blocked, #652/#657 open drafts untouched, no Sim101 proof from the user's PC. An owner-operated Sim101 practice fill exists on a separate ATI path, and the installed-AddOn hash mismatch was verified 2026-12-11 as line-endings only (LF vs CRLF); there is still no fresh PC observation, native NinjaScript compile/load, callback, or Simulation qualification, and compile evidence covers a pinned blob, not checked-in `9cddfd0c`, so landed main still should not be installed.
- The candidate awaiting pin-or-integrate is a local-only tree (`d7b2827f…`, checkpointed in #515 on 2026-12-12, not remotely reproducible, dispatch off); whether Astra means it to supersede main or is only checkpointing is unknown. Unblocking takes Astra integrating it remotely with exact-head CI, or an explicit #515/#334 decision pinning `9cddfd0c` as the release candidate.
- The Builder daily-loss conflict is unresolved, with an MFFU-support clarification drafted but not sent; the user's pending calls are send-or-hold on that clarification and pin-or-integrate / owner-PC session. The 2026-12-28 rules research added a Blue Row Desk live-transition regime for Sim Funded accounts bought on or after 2026-12-23 (declining an invitation permanently limits the user to Eval-to-Live products) and Eval-to-Live plans (2StepLive $157, 1StepLive $444, NinjaTrader support unconfirmed); automation/API policy remains unresolved.
- Since 2026-12-29 the Astra name also appears in Pocket: the user referred to "currently confused Astra 6.3 models running on ultra code" (`message:94c635d6-3999-4013-885c-65c179ab0015`), and Muse's reports seed the roster with Astra 6.3 models claiming T-001 (archive upload / move to GitHub Releases, GitHub write-access blocker noted); a screenshot the user shared showed that workspace had checked Issue #5, confirmed it owns T-001, and was polling for archive part links. The evidence does not establish whether the Astra 6.3 workspace is the same worker as the MFFU-lane Astra, so the identities are not merged. Muse's 2026-12-30 reports also name an "Astral" holding T-215/T-007 claims, spelled differently and likewise not merged.
- Pocket T-001 status: all 501 Dec 29 archive chunks and 404/404 full-delta chunks were linked on 2026-12-30 and the vault repo stays public by the user's decision so no workspace gets blocked, but Releases still shows 0 because Muse's connector cannot create releases or upload assets. The T-001 workspace must download, verify, restore, then upload via `gh`; no completion was reported through 2026-12-31, as the earliest links began expiring that evening CT.

## History
- 2026-12-10: The user set Task 1 for Muse and Pepe to work together on MFFU NinjaTrader sim and live, "without disturbing the Astra worker currently working there" (`memory/2026-12-10.md#L135`).
- 2026-12-10: Muse's recon reported Astra is "in it right now" on the MFFU lane, with PR #640, the draft stack, and a claim on the order gateway, and proposed monitoring only, with neither Muse nor Pepe touching Astra's paths (`message:assistant-msg-93997554-7f20-8948-2588-56cf7b47025d`).
- 2026-12-10: The proposed Astra-safe division was Muse monitoring PR #640, issue #515, and the draft stack read-only, and Pepe researching MFFU rules and drafting a sim test runbook in a separate doc/branch, with neither touching Astra's claimed paths (`memory/2026-12-10.md#L145`).
- 2026-12-10 evening: PR #640 merged at 8:08 PM CT; PR #641 stayed open/clean, issue #515 remained 0/11 gates, and the next proof was Sim101 on the user's PC (`message:assistant-msg-edf72bfe-322a-6de2-1d7b-fc317a72956c`).
- 2026-12-11: PR #642 merged (ATI receipts); the installed-AddOn hash mismatch was corrected to line-endings-only and independently verified, with issue #515 still 0/11 gates and no native compile/load or Simulation proof (`memory/2026-12-11.md#L125`, `message:assistant-msg-01a266ae-bb2e-7811-9e4d-f733716dd6ee`).
- 2026-12-11: PR #643 merged but passed no gate, because install/native-compile evidence covers only an intermediate AddOn build while landed main was only SDK-compiled (`message:assistant-msg-08cb659b-a728-a551-b838-36dfca55ce41`).
- 2026-12-12: A combined source-qualification checkpoint in #515 made the candidate a local-only tree (`d7b2827f…`); Muse told the user to hold the MFFU PC session and not install landed-main `9cddfd0c` yet, pending Astra integrating remotely or a pin decision (`memory/2026-12-12.md#L59`, `message:assistant-msg-35c62424-5c45-e57e-3aa4-aff893d61e71`).
- 2026-12-23: Monitor check found MFFU unchanged (#515 open 0/11, #641 open, #652/#657 open drafts, no Astra handoff).
- 2026-12-25: Friday digest found MFFU unchanged again, with the user's send-or-hold and pin-or-integrate decisions still pending (details in Facts).
- 2026-12-28: Weekly MFFU rules research surfaced the Blue Row Desk live-transition regime and Eval-to-Live plans; no gate completed (details in Facts).
- 2026-12-29: Pocket became the overriding priority and non-Pocket schedulers were cut; the Astra workspace claimed Pocket T-001 while archive access for the other models was still incomplete (details in Facts).
- 2026-12-30: All 501 archive chunks linked after the user's approval taps and the repo kept public by the user's decision; T-001's Releases move still pending (details in Facts).

## The relationship
The observed tie is that the user coordinates the Icarus MFFU work around Astra's active lane: the user named Astra as the worker currently doing that work and instructed Muse and Pepe not to disturb it (`message:3eb522f0-6cf1-434b-9deb-50698a04f2e6`). Muse's schedulers preserved the Astra no-touch boundaries and monitored PRs/gates read-only, reporting mainly on change (`memory/2026-12-10.md#L162`); those schedulers were paused in the 2026-12-29 cut, but the no-touch boundaries stand. The lane remains untouched, and the Sim101 proof from the user's PC is on hold until Astra integrates the local-only candidate remotely or `9cddfd0c` is explicitly pinned as the release candidate; the 2026-12-23 and 2026-12-25 checks found no change or handoff. Since 2026-12-29 the Astra name also appears in the user's Pocket handoff to their other models, with the Astra workspace holding the claimed archive task — parts fully linked on 2026-12-30, the Releases move still pending through 2026-12-31 as links began expiring; whether that is the same worker as the MFFU-lane Astra is not established in the evidence. No other nature of the tie is stated by the user in the evidence.

## In common
- The MFFU NinjaTrader bridge in `reppiks490/Icarus`: C# NinjaTrader AddOn, Python gateway/policy/risk stack, and coordination in issue #515 (`message:assistant-msg-93997554-7f20-8948-2588-56cf7b47025d`).
- Since 2026-12-29, the Pocket-to-infinity-ultra vault handoff: the Astra workspace's claimed T-001 archive/Releases task, the coordination roster and claim protocol adapted from Icarus patterns, and the other models' access to the archive parts.

## Open threads
- [ ] Astra handoff on the MFFU lane; until then the no-touch zone stands (read-only monitoring paused since the 2026-12-29 scheduler cut) (`memory/2026-12-10.md#L141`).
- [x] PR #640 package verification landing; completed 2026-12-10 at 8:08 PM CT when PR #640 merged, after which sim still needed AddOn install on the user's PC, NinjaTrader compile, Simulation account pairing, and end-to-end lifecycle proof (`message:assistant-msg-edf72bfe-322a-6de2-1d7b-fc317a72956c`).
- [ ] Pin-or-integrate decision for the MFFU candidate: Astra integrates the combined local-only tree (`d7b2827f…`) remotely with exact-head CI, or an explicit decision in #515/#334 pins landed-main `9cddfd0c` as the release candidate; still unknown as of the 2026-12-25 digest whether the tree supersedes main or is only a checkpoint (`memory/2026-12-12.md#L59`).
- [ ] Sim101 proof on the user's PC for the MFFU NinjaTrader setup; PRs #640, #642, and #643 are merged, PR #641 remains open, MFFU is 1/14 gates with issue #515 still 0/11 as of the 2026-12-25 digest, and the PC session is on hold pending the pin-or-integrate decision (`message:assistant-msg-8cf0c223-801a-a812-0eef-0be265da1495`, `message:assistant-msg-35c62424-5c45-e57e-3aa4-aff893d61e71`).
- [ ] Pocket T-001, claimed by the Astra workspace on 2026-12-29: download, verify, and restore the linked archives (501/501 plus 404/404 full-delta chunks) and upload them to GitHub Releases for durable storage; still pending through 2026-12-31 as the earliest links began expiring (Dec 29 body from 2026-12-31 evening CT), and Releases would not be private until the user flips the repo from public.

## Strengthening


