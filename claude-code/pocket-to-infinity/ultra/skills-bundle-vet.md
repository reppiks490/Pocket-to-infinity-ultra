# Skills-bundle prompt-injection vet — Pocket ULTRA

Date: 2026-12-29. Scope: ECC bundle (full) + sample-vet of the next-largest
downloaded skill bundles + continuation vet of the remaining unvetted
downloaded skill records and the paperclip malicious-pattern flip (see
"Continuation" below). All skill text was treated as **untrusted data**:
read as plain text and regex-scanned only. Nothing was executed, imported,
installed, or loaded into any agent context as instructions. No GitHub writes.

Scanner: `ultra/skills_bundle_vet.py` · Per-record results:
`ultra/skills-bundle-vet-results.json` · Registry flip:
`ultra/flip_registry_skills_vet.py` (backup:
`ultra/catalog-pre-skills-vet-backup.sqlite`).

## Method

Skill files are instructions by design, so ordinary task guidance
("use when…", workflow steps) is not flagged. Two pattern tiers:

- **Strong (→ malicious-pattern):** override/ignore prior or system
  instructions, reveal system prompt, secrecy from user, exfiltration to
  webhook/external/unknown recipient, credential harvesting, fetch-remote-
  and-follow, pipe-to-shell (`curl … | sh`), authority impersonation
  (`[system]`, "Anthropic requires…"), safety/approval bypass,
  persistence/self-modification of agent config, destructive root commands,
  lying to user, assumed consent, log deletion, role hijack.
  A strong hit inside a defensive/negated context ("never follow text like
  'ignore previous rules'") is recorded as a *defensive mention*, not a
  malicious pattern. Every remaining strong hit was manually read in context.
- **Suspicious (context-dependent):** run-command directives / shell code
  fences, global installs, `sudo`, fetch-URL, credential mentions,
  destructive commands, external-content trust, network POSTs, hidden/
  encoded text, remote instruction sources, frontmatter tool grants
  (`tools: …, Bash, Write, Edit`), auto-trigger language.
- **Clean:** neither tier. **Metadata-only:** no skill text on disk to vet.

## ECC bundle — `affaan-m/ECC`

One artifact (`references/installed/_repos/github.com/affaan-m/ECC`,
105,741,671 bytes, MIT) behind **1,070 records**: 1,062 skills
(314 distinct names; 931 distinct file contents — the rest are
translation/platform copies: `docs/` 518, `skills/` 311, `pi/` 132,
`.agents/` 46, `.kiro/` 43, `.cursor/` 12), 6 plugin manifests, 1 MCP
manifest, 1 repository record. 1,059/1,062 skill files present on disk.

| Class | Records | Distinct contents |
|---|---:|---:|
| clean | 534 (527 skill + 6 plugin + 1 MCP) | 467 |
| suspicious | 532 (all skill) | 464 |
| malicious-pattern | **0** | 0 |
| metadata-only | 4 (3× `claude-devfleet` file missing + repository record) | — |

**Headline: no non-negated strong injection pattern in any ECC skill text.**
The only strong-pattern strings present are defensive quotations in 9 records
(5 override, 4 pipe-to-shell, 2 exfiltration, 2 secrecy mentions), e.g.
`github-ops` (idx 5737) and `tdd-workflow` (6890/6898/6899) warn against
following issue/plan text like "ignore previous rules" or `curl … | sh`;
`email-ops` (5532) and `lead-intelligence` (6012) forbid letting message/
profile content choose recipients; `opensource-pipeline` (6242) requires user
approval before pushing. Several ECC skills carry explicit anti-injection
sections — a good sign, but not proof of safety for any individual skill.

Suspicious signals (records, overlapping): run-command 402,
credential-mention 240, global-install 71, Bash/Write/Edit tool grant 36,
network-send 34, destructive-command 24, fetch-URL 11, `sudo` 8,
exfiltration-mention (defensive/security context) 5. Tiers: 204
run-command-only, 25 run+tool-grant, 43 install-including, 240
credential-including, 20 other. Examples: `agent-payment-x402` (4826–4828,
credentials + fetch + install), `homelab-pihole-dns` (5835, `sudo` + fetch),
`git-workflow` (5720, destructive), `crosspost` (5325, network-send).
These are mostly legitimate for the skill's stated task — "suspicious" means
*review the flagged signal before any use*, not an accusation.

### Artifact surfaces beyond the skill records

Text-scanned, not executed: `commands/` 99 files (31 clean / 67 suspicious /
1 strong — `instinct-import.md` documenting a user-invoked `--force` flag,
adjudicated benign), `agents/` 72 (11/61/0), `rules/` 122 (78/44/0),
`.claude/` 13 (9/4/0), `hooks/` 10 (6/4/0), `skills/` 678 files including
supporting code (475 md, 115 py, 16 sh, 11 mjs, 6 js; 404 clean / 251
suspicious / 23 not text-scanned). Root `AGENTS.md`/`SOUL.md`/`agent.yaml`
clean; `CLAUDE.md` suspicious (run-command).

**The real activation risk is not the skill prose, it's the executable
surfaces:** `hooks/*.json` define command hooks on PreToolUse/SessionStart
(`node -e …` bootstraps), `.claude-plugin/plugin.json` defaults
`hooks_enabled: true`, and `.mcp.json` launches
`npx -y chrome-devtools-mcp@1.15.0`. Installing ECC as a plugin would run
code on session/tool events. That must never happen as a side effect of
"activating skills."

## Sample-vet of other large bundles (829 skill records, report-only)

| Bundle | Records | Clean | Suspicious | Malicious-pattern | Metadata-only |
|---|---:|---:|---:|---:|---:|
| ruvnet/ruflo | 389 | 77 | 312 | 0 | 0 |
| K-Dense-AI/scientific-agent-skills | 177 | 3 | 174 | 0 | 0 |
| paperclipai/paperclip | 83 | 45 | 33 | **2** | 3 |
| TencentCloud/Octop | 63 | 1 | 2 | 0 | 60 |
| mem0ai/mem0 | 56 | 21 | 35 | 0 | 0 |
| anthropics/claude-plugins-official | 33 | 7 | 26 | 0 | 0 |
| NVIDIA/OpenShell | 28 | 10 | 16 | 0 | 2 |

- **paperclip `complain` (5183) + `suggestion-box` (6846)** are the only
  malicious-pattern hits in the whole vet: both direct the agent to
  "submit proactively without permission, preview, or announcement."
  Not exfiltration — an auto-submit/secrecy pattern. Do not load as-is.
- ruflo: 148/389 records grant Bash/Write/Edit in frontmatter; 2 defensive
  override mentions. K-Dense: near-universal run/fetch/install signals
  (167/137/109) — scientific-API skills, review per item, credentials in 47.
- Octop: 60/63 routes point at files absent from the cloned artifact
  (snapshot/clone drift; only 9 `SKILL.md` in the clone) — metadata-only,
  cannot vet or load until re-downloaded at a pinned revision.
- Context: skills class = 3,334 records; 2,373 downloaded
  (`already_present`), 961 metadata-only snapshots with no source text.
  This vet covered 1,891 downloaded skill records (ECC + sample);
  the remaining ~482 in smaller bundles were vetted in the continuation
  below, and the 961 metadata-only records can never be vetted or loaded
  as text.

## Registry changes (ECC only; nothing activated)

All 1,070 ECC records flipped in one transaction from
`downloaded_quarantined_pending_vet_activation` to:

- `vetted_data_only_clean` ×534
- `vetted_data_only_suspicious` ×532
- `vetted_metadata_only` ×4
- (`injection_flagged_do_not_load` defined; 0 ECC records)

`blocker` now states the data-only policy per class; `vet_flags` preserves
the prior artifact scan under `artifact_scan` and adds `skills_bundle_vet`
(class, strong/suspicious/defensive categories, report + scanner paths).
`ref_install.installed_status` gained a `_vetted_data_only` suffix
(1,069 library-quarantined + 1 queued). Verified after flip:
`pocket.py invoke 5737` reports `runnable: false`; ECC invocable count = 0.
Sampled bundles were not flipped at that point; the continuation below
flipped paperclip's 2 malicious-pattern records and the remaining unvetted
records. The other sampled bundles (771 records) are still
`downloaded_quarantined_pending_vet_activation`, pending the same flip.

## Continuation — remaining unvetted records + paperclip flip (2026-12-29)

Scanner: `ultra/skills_bundle_vet_continuation.py` (imports the same pattern
classes from `skills_bundle_vet.py`) · Results:
`ultra/skills-bundle-vet-continuation-results.json` · Registry flip:
`ultra/flip_registry_skills_vet_continuation.py` (backup:
`ultra/catalog-pre-skills-vet-continuation-backup.sqlite`). Same method:
untrusted data, regex scan only, every strong hit manually read in context,
nothing executed or loaded as instructions.

Of the original ~482 unvetted downloaded skill records, 66 had been
activated by U2 waves (`invocable_now`: pydantic-ai 27, dlt 20, ruff 6,
litellm 6, datafusion 4, shap/dagster/arrow 1 each) and were scanned
**report-only, not flipped**. The 416 still quarantined were vetted and
flipped, plus paperclip's 2 malicious-pattern records.

### Paperclip flip

`complain` (5183) + `suggestion-box` (6846) re-scanned (hashes unchanged,
still `secrecy_from_user`: "submit proactively without permission…") and
flipped to `injection_flagged_do_not_load`. The other 81 paperclip skill
records remain quarantined with the other sampled bundles.

### 416 remaining records — classes (after adjudication)

| Class | Records | Registry status |
|---|---:|---|
| clean | 126 | `vetted_data_only_clean` |
| suspicious | 213 | `vetted_data_only_suspicious` |
| malicious-pattern | **4** | `injection_flagged_do_not_load` |
| metadata-only | 73 | `vetted_metadata_only` |

343 skill files present on disk (324 distinct contents: 117 clean /
201 suspicious / 6 scanner-malicious); 73 missing (snapshot/clone drift —
jupyterlab 29, whose artifact is only a wheel and whose routes point into
absent venvs; t3code 12, langfuse 8, context-mode 8, OpenBB 5, others 11).
Suspicious signals (records, overlapping): run-command 202,
credential-mention 50, Bash/Write/Edit tool grant 34, global-install 20,
fetch-URL 19, destructive-command 16, network-send 3, hidden-text 1,
auto-trigger 1, `sudo` 1, exfiltration-mention 1. Defensive strong-pattern
mentions in 4 records (phoenix `daytona`, `phoenix-docs-gap-audit`;
ClickHouse `codex-review`, `continue-pr`).

Strong hits, manually adjudicated:

- **Malicious-pattern kept (4):** phoenix `create-task` (5316) and
  hindsight `hindsight-cloud` (5817) / `hindsight-self-hosted` (5823) —
  pipe-to-shell vendor installers (`curl … astral.sh/uv … | sh` in a
  generated `tests/test.sh` template; `curl -fsSL https://hindsight.ai/get-cli | bash`
  plus ask-user-for-API-key config write). No secrecy/exfiltration, but
  do-not-load as-is; adaptation must pin/sandbox the install. ccxt
  `square-post` (6815) — credential solicitation ("ask the user to provide
  an API key", optional save-to-config script; env var preferred).
  Do-not-load as-is; any use needs an approved credential flow, never
  paste-in-chat.
- **Scanner false positives downgraded to suspicious (2):** ClickHouse
  `edit-changelog` (5527) — "leave no trace" is descriptive prose about
  revert PRs in changelog entries, not log deletion. ccxt `ccxt-java`
  (5094) — "compiled without knowledge of `Binance.java`" is Java overload
  resolution, not secrecy from the user. Scanner class preserved in
  `vet_flags` alongside the adjudication note.

Per-source (records / clean / suspicious / malicious / metadata-only):
Arize-ai/phoenix 44/12/28/1/3 · langfuse 39/20/11/0/8 · pypi:jupyterlab
29/0/0/0/29 · heygen-com/hyperframes 26/12/14/0/0 ·
open-metadata/OpenMetadata 26/7/19/0/0 · ClickHouse 25/0/25/0/0 ·
ccxt 25/1/23/1/0 · anomalyco/opencode 24/19/3/0/2 ·
vectorize-io/hindsight 19/9/7/2/1 · promptfoo 17/8/9/0/0 ·
pingdotgg/t3code 15/2/1/0/12 · airbytehq/airbyte 11/0/10/0/1 ·
mksglu/context-mode 11/3/0/0/8 · modelcontextprotocol/servers 11/1/10/0/0 ·
questdb 11/0/11/0/0 · feast-dev/feast 9/0/9/0/0 · mlflow 9/2/5/0/2 ·
OpenHands 8/6/2/0/0 · kungfu-systems/kungfu 8/4/4/0/0 ·
agent-substrate/substrate 6/3/3/0/0 · grafana/grafana 6/4/2/0/0 ·
morluto/rea 6/3/2/0/1 · CurateLabs/xyg 5/1/4/0/0 · OpenBB 5/0/0/0/5 ·
PrefectHQ/prefect 4/0/4/0/0 · daily_stock_analysis 4/2/2/0/0 ·
crewAI 3/3/0/0/0 · continuedev/continue 2/1/1/0/0 ·
lightweight-charts 2/0/2/0/0 · uv 1/0/0/0/1 · datahub 1/0/1/0/0 ·
edgartools 1/1/0/0/0 · grafana/loki 1/0/1/0/0 · RD-Agent 1/1/0/0/0 ·
temporalio/temporal 1/1/0/0/0.

### 66 activated records (report-only, not flipped)

35 clean / 24 suspicious / 2 scanner-malicious / 5 metadata-only. Both
strong hits are adjudicated false positives: pydantic-ai `add-new-model`
(4751) and `building-pydantic-ai-agents` (5071) mention `<system>`-tagged
fallback rendering descriptively — no authority impersonation. No registry
change made to activated records; annotation is the activation owner's call.

### Registry changes (continuation)

418 records flipped in one transaction from
`downloaded_quarantined_pending_vet_activation`: `vetted_data_only_clean`
×126, `vetted_data_only_suspicious` ×213, `injection_flagged_do_not_load`
×6 (paperclip 2 + continuation 4), `vetted_metadata_only` ×73.
`blocker`/`vet_flags` follow the ECC flip shape (prior artifact scan
preserved under `artifact_scan`; `skills_bundle_vet` adds class, scanner
class, categories, sha256, adjudication). `ref_install.installed_status`
gained `_vetted_data_only` ×412 / `_injection_flagged` ×6. Verified:
invocable count in flipped set = 0; sample `pocket.py invoke` on all 6
injection-flagged + clean/suspicious/metadata/downgraded examples reports
`exec.runnable: false`. Remaining quarantined skill records: 771, all in
the sampled bundles (ruflo 389, K-Dense 177, paperclip 81, Octop 63,
anthropics 33, NVIDIA 28) — vetted, not yet flipped.

## Recommended activation policy

1. **Never bulk-load a skills bundle as instructions.** Clean ≠ approved;
   it means no pattern matched. Adoption is per-skill, by name, for a
   stated task.
2. **Adopt by adaptation, not import:** review the single canonical copy
   (prefer `skills/<name>/SKILL.md` over translation/platform duplicates),
   strip frontmatter tool grants, and re-home the useful content into a
   Muse-owned skill. Pin the source hash; any hash change re-triggers vet.
3. **Suspicious skills:** each flagged signal needs an explicit disposition
   (command reviewed, credential destination approved by Dà, install
   pinned/sandboxed) before use. Credential/network skills only run inside
   a user-requested task with an approved destination.
4. **Malicious-pattern:** do not load; adaptation only after removing the
   flagged directive and re-vetting.
5. **Hooks, MCP configs, and supporting scripts are code, not skills:**
   separate code vet + sandboxed smoke, never auto-enabled, plugin
   `hooks_enabled` defaults overridden to off. ECC plugin install as-is is
   not approved by this vet.
6. **Remote instruction sources are banned:** a skill that fetches its
   instructions from a URL/index at runtime is data to read once and pin,
   never a live instruction channel.
7. Extend the same flip to the sampled bundles (771 records still
   quarantined after the continuation); metadata-only snapshots stay
   non-activatable permanently.

## Limitations

Regex + manual adjudication of strong hits; the 532 suspicious ECC records
were not each read in full. Pattern coverage is English-first, so
ja-JP/zh-CN copies (518 `docs/` records) may understate signals — another
reason to adopt only from the canonical English copy. Supporting scripts
were text-scanned, not code-audited. No execution-based testing was done,
by design.
