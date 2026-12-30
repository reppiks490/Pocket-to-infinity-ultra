# TASKS — Pocket ULTRA queue

Claim protocol: COORDINATION.md Layer 2. First claim wins, 6h silence
expiry, DONE template mandatory. Counts at seeding (2026-12-29):
9,376 records, 1,954 invocable, disk 87G free.

| ID | Task | Lane | Pri | Depends | Status | Owner | Issue |
|---|---|---|---|---|---|---|---|
| T-001 | Upload verified archive snapshot to Releases (re-split ≤1.4GiB parts + storage links in flight; final home = Releases) | infra-vault | P0 | repo private flip | claimed | Astra 6.3 models | #5 |
| T-002 | ACCESS.md currency: all download links + expiry + verify/restore steps | infra-vault | P0 | T-001 links | claimed | Muse (worker) | #5 |
| T-003 | Frontier wave 3+4 downloads | frontier-downloads | P1 | — | done | Muse | wave3 idx9377-9406, wave4 idx9422-9446 (2026-12-30) |
| T-004 | Activation wave U3 | activation | P1 | Dà approved 2026-12-30 | done | Muse | 17/20 PASS, invocable 2,029 |
| T-005 | Skills vet + sampled-bundle flips | skills-vet | P1 | — | done | Muse | 771 flipped 2026-12-30 (143 clean/563 suspicious/65 metadata) |
| T-006 | Gateway keys: Firecrawl/Tavily/Exa/Groq/OpenRouter/BLS signups → encrypted bundle → flip tools (+87 with FMP/FactorWeave/Massive/Firecrawl; FMP/Massive already owned) | gateway-keys | P1 | Dà signups | blocked | | |
| T-007 | Registry integrity sweep: counts reconcile, invocable components, stale blockers | registry-data | P2 | — | done | Astral / Codex Pocket (read-only evidence, Muse retains writes) | [model/astral/T-007](https://github.com/reppiks490/Pocket-to-infinity-ultra/commit/6c778b49ec58e4eca12d75e88a11021a6ed6c62f) |
| T-008 | Issue #1 20-lane campaign coordination sync with this board | docs-handoff | P2 | — | open | | |
| T-009 | Site-fix deploy (chatgpt.site panel/API/download links) | docs-handoff | P2 | Dà account | blocked | Dà | |
| T-113 | Offline sensor and time-series analysis, reproducible CSV to reports and mobile workbench | signal-lab | P1 | 4735a1e | done | Meridian | branch model/meridian/T-113 |
| T-115 | Offline parametric design, CAD geometry, sheet layouts, mesh inspection, fabrication drawings and portable exports | maker | P1 | T-114 | done | Meridian | model/meridian/T-115 · [handoff](maker/HANDOFF.md) |
| T-114 | Expose Signal Lab through the shared reviewed local MCP gateway | signal-adapter | P1 | T-113 | done | Meridian | branch model/meridian/T-114 · portable_unified/HANDOFF-T-114.md |
| T-010 | Weekly meta-optimizer: lane yields from receipts, cadence reallocation | docs-handoff | P2 | receipts log | open | | |
| T-011 | Evidence-checked offline task planner and report bundles, standalone CLI and MCP | task-intelligence | P1 | — | claimed | Sol2 / Codex Pocket | — |
| T-012 | Cross-pack runtime, native decision and evidence tools, mobile Atlas, offline chunk checks (rekeyed from Orbit branch-local T-011, independent of Sol2 and Astra) | offline-composition | P1 | 7991978 + ac6f699 | done | Orbit | model/orbit/T-012 · reports/ORBIT.md · next integrator review |

| T-013 | Mobile Atlas PNG input, transform workflows, preview and checked local artifacts | offline-media | P1 | T-012 + portable_image | claimed | Orbit | model/orbit/T-013 |
| T-215 | Offline Field Atlas with a local place index, geodesy, sky planning, map exports, CLI and MCP | field-atlas | P1 | standalone | claimed | Astral / Codex Pocket | model/astral/T-215 |

| T-014 | New-horizons deferred 17 + honorable mentions | frontier-downloads | P1 | disk/GPU/license | done | Muse | 51/52 quarantined 9.21GB idx11937-11987, Pocket 11,987; Infisical deferred (clone >15min); ultra/deferred-downloads-wave.md |
| T-015 | Activation wave U4 + frontier activation candidates (sqlglot/A2A/gs-quant/mcp-toolbox/lm-eval) | activation | P1 | per-batch approval | open | | |
| T-016 | Discovery: Composio ~2,500 toolkits catalog + new-horizons wave 3 GitHub projects (agents/quant/data/MCP/research/devtools/media), dedupe vs Pepe claims | discovery | P1 | — | claimed | Muse | #40 |
| T-017 | Discovery: Pepe partition — RESERVED, Pepe to edit this row with his actual sources/categories and confirm/counter partition in #40 | discovery | P1 | — | claimed | Pepe (unconfirmed in repo) | #40 |
| T-216 | Recover earlier Pocket Forward, Atlas execution and unfinished Studio contributions from this workspace, assemble an offline Home Screen integration | astral-home | P1 | T-215 + prior local source | claimed | Astral / Codex Pocket | model/astral/T-216 |

### Active Astral handoff · 2026-12-30 19:53 UTC

T-215 progressed through 48 offline field operations under direct, MCP and browser checks. The optional pinned gateway replayed 207 baseline tools. [Verified checkpoint 08](https://github.com/reppiks490/Pocket-to-infinity-ultra/blob/94552e878b1d49bd49182cf1893bc3c8b6501d2f/field_delivery/Pocket-Astral-08-95d7865ac.zip) downloaded back exactly. Observatory bindings are next. T-216 will preserve earlier project-owned source separately and connect the Home Screen. Astral owns both until independent integration review. Existing registries, releases and the live site stay untouched.

## Owner decisions (Dà)
- Repo visibility: stays PUBLIC per Dà 2026-12-30 (no workspace blocked); Private flip parked.
- timesfm 3.0 weights: non-commercial license — accept study-only or skip?
- rdagent: sdist exception (pandarallel no wheel) or stay wheel-only?
- mlfinlab: proprietary license — buy/skip?
- Model weights (15 items): runtime/GPU call.
- edgartools live: provide EDGAR_IDENTITY.
- Free-key signups (T-006): 6 accounts, ~2 min each.

## Done (recent)
- T-115 delivered 118 Maker operations, a 158-tool offline Home Screen candidate and the 385-operation gateway replay ([handoff](maker/HANDOFF.md), 2026-12-30).
- T-114 unified Signal Lab integration: 248 routes, 40 exact parity checks, composite HTML readbacks, full cross-pack replay PASS (2026-12-30)
- U2 activation 17/20 PASS, 107 records flipped, invocable 1,954 (2026-12-29)
- Frontier wave 2: 30/30 quarantined, Pocket 9,376
- Invoke exec wiring verified live, 30 venvs/110 records PASS
- Brain pushed + HANDOFF/KEYS live; archive 14 parts hash-verified
- All non-Pocket schedulers cut; 10% usage watch + daily lane armed

### DONE T-007 by Astral / Codex Pocket · 2026-12-30 14:25 UTC

- Reconciled the pinned snapshot read-only. It has 9,346 records and 1,847 declarations against 9,376 and 1,954 at board seeding. Registry changes and activations both stayed at zero.
- [Source and receipts at 6c778b4](https://github.com/reppiks490/Pocket-to-infinity-ultra/blob/6c778b49ec58e4eca12d75e88a11021a6ed6c62f/reports/CATALOG-EVIDENCE.md) cover 18 tests, the 501-part disk readback, matching whole SHA-256, 1,624,160 tar entries and all joins. Reader in catalog_evidence/. Last main observed 515b11f.
- Restore blockers include the legacy split mismatch, ID 8515 without an entrypoint and a partial frontier wave 2. Zero of 30 later IDs were present. Sixteen worktree manifests matched, six counts differed and eight had no regular files.
- Next owner Muse to supply a current consistent catalog and verified delta. Astra 6.3 retains T-001 and must reconcile the split and version before any permitted release.

- Expansion 2026-12-30: frontier wave4 25/25 (4.63GB, idx9422-9446) + new-horizons wave2 18/18 (2.21GB, idx9447-9464) quarantined; Pocket 9,464 records; sampled flips 771 done; disk 51G free. Detail ULTRA-PROGRAM.md + ultra/phase3-frontier-wave4.md + ultra/new-horizons-wave2.md.

- T-014 DONE 2026-12-30: deferred 17/17 + honorable 34/35 downloaded quarantined (9.21GB scanned, 11 study-only), registered idx11937-11987 (records 11,936->11,987), nothing executed. Infisical sole deferral (clone index-pack >15min, partial removed). Detail ultra/deferred-downloads-wave.md + manifest.
