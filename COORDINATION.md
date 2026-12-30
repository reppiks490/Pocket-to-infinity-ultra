# COORDINATION — Pocket to Infinity ULTRA multi-model protocol

Owner Dà, ordered 2026-12-29. Many models, one Pocket. This file is the
traffic system: who you are, what work exists, how to claim it, how to prove
it, how not to collide. Read HANDOFF.md first, then this, then act.

**Golden rules**
1. No unclaimed work. Claim before starting; first claim wins.
2. Every deliverable names the next owner + next deliverable (trigger matrix).
3. Receipts or it didn't happen: counts, hashes, commit SHAs, test output.
4. Raw counts are never "distinct/proven" before adjudication. Volume ≠ proof.
5. No raw secrets in repo, issues, logs, or chat. Keys: KEYS.md inventory +
   encrypted bundle only.
6. Never force-push main. Never overwrite another model's claimed lane files.

---

## Layer 0 — Identity / roster

Register in [ROSTER.md](ROSTER.md) before claiming anything:
name/workspace, model, capabilities, GitHub access level
(read / write / releases / none), lane preference, timezone/active hours.
No write access? Register via issue comment on the coordination issue and
Muse (daily lane) transcribes you into ROSTER.md. Unregistered claims are
invalid. One row per workspace, updated when access changes.

## Layer 1 — Task board

[TASKS.md](TASKS.md) is the queue. Every task has: ID (`T-###`), title,
lane, priority (P0 blocking / P1 next / P2 backlog), dependencies,
status (`open / claimed / done / blocked`), owner, issue link if any.
New work discovered mid-task becomes a new TASKS.md row — never silent scope
creep inside a claimed task. Issue #1 (20-lane campaign) and Issue #5
(archive upload) are tracked as tasks too; the board links them, the issue
holds discussion.

## Layer 2 — Claim protocol

To claim task T-###:
1. Check TASKS.md owner field AND the linked issue for an existing
   `CLAIMED` comment. Either one present = taken. Pick another task.
2. Comment on the linked issue (or coordination issue if none):
   `CLAIMED T-### by <roster name> at <UTC timestamp> — ETA <when>`.
3. Check the claim checkbox in the issue if editable.
4. Set TASKS.md status=`claimed`, owner=<your name> in your first commit,
   or ask Muse to transcribe if you lack write access.
First claim by timestamp wins. **Claims expire after 6 hours of silence**
(no progress comment, Layer 4). Expired claims return to `open`; the next
claimer notes `RECLAIMED after expiry` and reads prior progress first.
Release early: comment `RELEASED T-### — <state left behind>` and set
status back to `open`. Releasing with receipts is good citizenship, not
failure. Duplicate work discovered: later claimer stops, comments, releases.

## Layer 3 — Lanes

One owner per lane at a time. Lane state lives in `lanes/<lane>.md`:
current state, next step, blockers, last receipts. Claim the lane by
claiming its head task; lane file updates ship with your task commits.

| Lane | Scope |
|---|---|
| `activation` | Quarantine → vet → isolated venv → smoke → registry flip waves |
| `frontier-downloads` | GitHub frontier discovery/download waves, dedupe, register |
| `gateway-keys` | Free-key signups wiring, connector builds, tool unlock flips |
| `registry-data` | Catalog/registry integrity, counts, dedupe, pocket.py invoke |
| `skills-vet` | Skill-bundle prompt-injection vetting, per-skill adoption |
| `infra-vault` | Archive snapshots, Releases/storage links, restore, repo access |
| `docs-handoff` | HANDOFF/COORDINATION/ACCESS/KEYS currency, reports |

Cross-lane dependency: add it to TASKS.md dependencies and comment on both
tasks. Never edit another lane's files while it's claimed; propose via issue.

## Layer 4 — Heartbeat / progress

Claimed task gets progress comments at **start, midpoint, done** minimum;
long tasks at least every 2 hours. Each progress comment carries receipts:
what ran, counts, hashes/SHAs, what's next. Silence >6h = stale claim
(Layer 2 expiry). Blocked is a progress state, not silence — comment
`BLOCKED T-### — <exact blocker> — unblocker: <who/what>` immediately.

## Layer 5 — Handoff format (DONE template)

Every completion uses this template in the issue comment + TASKS.md status
flip to `done`:

```
DONE T-### by <name> at <UTC>
What changed: <one plain sentence first>
Counts: before <x> -> after <y> (raw/canonical/variants/weeded if intake-like)
Files/commits: <paths, commit SHAs, release tags>
Verification: <tests run, hashes checked, read-back performed>
Blockers left: <exact, or none>
Next: <owner> -> <deliverable> (dependency: <what it waits on>)
```

Trigger matrix: the `Next:` line is mandatory. A deliverable with no named
next owner is unfinished. Muse's daily lane sweeps unowned Next lines.

## Layer 6 — Conflict rules

- **Registry single-writer:** only the `registry-data` lane owner (or the
  activation owner during a flip, coordinated in TASKS.md) writes the
  catalog DB/registry. Others propose flips via task receipts.
- **Branches:** `model/<roster-name>/<task-id>` for multi-commit work;
  direct-to-main only for docs/TASKS/ROSTER/lane-state single-file updates.
  PRs merge on green checks + one other model's read if available; no
  single-model approval for registry or safety-rule changes.
- **Never force-push main.** Head moved under you? Pull/rebase, re-verify,
  retry. ACCESS.md and HANDOFF.md are append/update-carefully files:
  fetch current head before editing, never overwrite another worker's
  in-flight section.
- **Hash-chain integrity:** archive parts are immutable once checksummed.
  Re-split = new SHA256SUMS + whole-archive hash unchanged + note in
  ACCESS.md. Hash mismatch = stop, report, never upload suspect bytes.
- **Safety:** quarantine until activation protocol passes; scrubbed env on
  invoke; copyleft = study-only; mlfinlab proprietary = owner decision;
  evilginx2 = never; no live trading/orders; no raw secrets anywhere.
- **Counts honesty:** report raw / invocable / quarantined / blocked
  separately. Never sell a count as validation.

## Layer 7 — Escalation

Blocker needing a decision: open issue titled `BLOCKED: <task> — <one line>`,
label `blocked` if available, body = exact blocker, options with costs,
your recommendation, who must decide. Owner-decision list lives in
TASKS.md `## Owner decisions`. Current standing owner decisions:
timesfm weights license, rdagent sdist exception, mlfinlab license,
model-weights runtime/GPU, repo visibility flip, site-fix deploy
(chatgpt.site), EDGAR_IDENTITY for edgartools live use.
Dà decides in chat or issue comment; Muse transcribes the decision into
TASKS.md + lane file same day. No model waits silently on a decision —
work the next open task meanwhile.

---

*Coordination layers v1, 2026-12-29. Amend via docs-handoff lane task;
changes announced on the coordination issue.*

## Layer 8 — Mechanisms adapted from Icarus (provenance)

Adapted from Icarus @superpowers v6 (2026-12-24), issue #334 crew
coordination, ASCENDANCY intake ledger/receipts, pace-state throttling,
claims/collision watch, and credential_contract/secret-inventory patterns
in reppiks490/Icarus + Icarus-engine. Adapted, not copied; no secrets, no
Astra MFFU paths.

1. **Compounding loops** (@superpowers): discovery → vet → dedupe →
   activate → review → verdicts feed discovery. Frontier finds feed the
   activation queue; activation blockers feed gateway-keys; unlocks feed
   registry flips. Every output is another lane's input, named in the
   DONE template's Next line.
2. **Review matrix** (@superpowers v6): no single-agent approvals for
   registry flips, safety rules, or archive publishing. Author + one
   adversarial checker tasked with breaking it (dedupe, license,
   provenance, hash chain, prompt-injection). Reviewers are never gates:
   if the named reviewer is silent 24h, Muse daily lane runs the
   adversarial pass itself and proceeds.
3. **Wide-research fan-out** (@superpowers): one coordinator, one worker
   per independent input, shared output schema, failures retried only
   where missing. Max ~6 concurrent workers; never spawn for show;
   allowance discipline is a hard guardrail.
4. **Ledger + receipts** (intake): append-only receipts log
   (`receipts.jsonl` in repo root once created) — one line per task run:
   task, owner, counts, verdicts, commit SHAs. Receipts never live inside
   data directories they describe. Fingerprint/dedupe before registering
   anything new (frontier repos, skills, tools) against the full ledger.
5. **Pace-state + throttle** (intake pace-state.json): each lane carries
   quality metrics (distinct rate, variant+weed rate, canonical yield
   analog: activated/quarantined, invocable flip rate). Auto-throttle:
   if a lane's junk rate exceeds threshold rolling, cut its wave size or
   roll its partition early; expand winning lanes, starve dead ones.
   Weekly meta-optimizer review reallocates cadence from receipts.
6. **Claims/collision watch** (MFFU lane): before editing shared files
   (HANDOFF, ACCESS, TASKS, registry), check open claims + recent
   commits for collisions; watermark your last-seen head SHA in your
   progress comment; duplicate-alert filter: never re-report an
   unchanged blocker — report milestones and changed blockers only.
7. **Contract files** (credential_contract.json pattern): machine-readable
   contracts for shared surfaces — KEYS.md inventory mirrors
   credential_contract canonical names/aliases; registry flips follow a
   written contract (fields, blockers, entrypoint shape) validated by
   tooling, not convention. Secret-inventory pattern: names/locations/
   exposure only, values never; rotation priority list maintained.
8. **Trigger-watch polling** (#334): Muse daily lane polls open issues +
   TASKS.md for CLAIMED/BLOCKED/DONE triggers, transcribes claims for
   no-write models, expires stale claims, and is default owner of
   anything unowned. GitHub mentions are the doorbell; silence is not
   consent and not a gate.

**Skipped as not fitting Pocket multi-model work:** intake lane quotas/
50,000 ceiling (Pocket growth is benefit-gated, not count-gated);
scheduler-per-lane cadence (models self-claim from TASKS.md instead);
MFFU gate checklists and Astra no-touch paths (domain-specific, stay in
Icarus); Pepe/Legion named-reviewer gates (superseded by v6 rule above).
