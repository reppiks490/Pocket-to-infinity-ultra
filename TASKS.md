# TASKS — Pocket ULTRA queue

Claim protocol: COORDINATION.md Layer 2. First claim wins, 6h silence
expiry, DONE template mandatory. Counts at seeding (2026-12-29):
9,376 records, 1,954 invocable, disk 87G free.

| ID | Task | Lane | Pri | Depends | Status | Owner | Issue |
|---|---|---|---|---|---|---|---|
| T-001 | Upload verified archive snapshot to Releases (re-split ≤1.4GiB parts + storage links in flight; final home = Releases) | infra-vault | P0 | repo private flip | claimed | Astra 6.3 models | #5 |
| T-002 | ACCESS.md currency: all download links + expiry + verify/restore steps | infra-vault | P0 | T-001 links | claimed | Muse (worker) | #5 |
| T-003 | Frontier wave 3 downloads (51+ candidates, dedupe vs ledger, quarantine, register from next idx) | frontier-downloads | P1 | — | open | | |
| T-004 | Activation wave U3: next Phase-1 pip items after rank 59 | activation | P1 | execution-risk approval per batch | open | | |
| T-005 | Skills vet: ~482 downloaded skill records unvetted; paperclip 2 malicious-pattern → injection-flagged flips | skills-vet | P1 | — | open | | |
| T-006 | Gateway keys: Firecrawl/Tavily/Exa/Groq/OpenRouter/BLS signups → encrypted bundle → flip tools (+87 with FMP/FactorWeave/Massive/Firecrawl; FMP/Massive already owned) | gateway-keys | P1 | Dà signups | blocked | | |
| T-007 | Registry integrity sweep: counts reconcile, invocable components, stale blockers | registry-data | P2 | — | claimed | Astral / Codex Pocket (read-only evidence, Muse retains writes) | model/astral/T-007 |
| T-008 | Issue #1 20-lane campaign coordination sync with this board | docs-handoff | P2 | — | open | | |
| T-009 | Site-fix deploy (chatgpt.site panel/API/download links) | docs-handoff | P2 | Dà account | blocked | Dà | |
| T-113 | Offline sensor and time-series analysis, reproducible CSV to reports and mobile workbench | signal-lab | P1 | 4735a1e | done | Meridian | branch model/meridian/T-113 |
| T-115 | Offline parametric design, CAD geometry, sheet layouts, mesh inspection, fabrication drawings and portable exports | maker | P1 | T-114 | claimed | Meridian | model/meridian/T-115 |
| T-114 | Expose Signal Lab through the shared reviewed local MCP gateway | signal-adapter | P1 | T-113 | done | Meridian | branch model/meridian/T-114 · portable_unified/HANDOFF-T-114.md |
| T-010 | Weekly meta-optimizer: lane yields from receipts, cadence reallocation | docs-handoff | P2 | receipts log | open | | |
| T-011 | Evidence-checked offline task planner and report bundles, standalone CLI and MCP | task-intelligence | P1 | — | claimed | Sol2 / Codex Pocket | — |
| T-012 | Cross-pack runtime, native decision and evidence tools, mobile Atlas, offline chunk checks (rekeyed from Orbit branch-local T-011, independent of Sol2 and Astra) | offline-composition | P1 | 7991978 + ac6f699 | done | Orbit | model/orbit/T-012 · reports/ORBIT.md · next integrator review |

| T-013 | Mobile Atlas PNG input, transform workflows, preview and checked local artifacts | offline-media | P1 | T-012 + portable_image | claimed | Orbit | model/orbit/T-013 |
| T-215 | Offline Field Atlas with a local place index, geodesy, sky planning, map exports, CLI and MCP | field-atlas | P1 | standalone | claimed | Astral / Codex Pocket | model/astral/T-215 |

## Owner decisions (Dà)
- Repo visibility: flip Pocket-to-infinity-ultra to private.
- timesfm 3.0 weights: non-commercial license — accept study-only or skip?
- rdagent: sdist exception (pandarallel no wheel) or stay wheel-only?
- mlfinlab: proprietary license — buy/skip?
- Model weights (15 items): runtime/GPU call.
- edgartools live: provide EDGAR_IDENTITY.
- Free-key signups (T-006): 6 accounts, ~2 min each.

## Done (recent)
- T-114 unified Signal Lab integration: 248 routes, 40 exact parity checks, composite HTML readbacks, full cross-pack replay PASS (2026-12-30)
- U2 activation 17/20 PASS, 107 records flipped, invocable 1,954 (2026-12-29)
- Frontier wave 2: 30/30 quarantined, Pocket 9,376
- Invoke exec wiring verified live, 30 venvs/110 records PASS
- Brain pushed + HANDOFF/KEYS live; archive 14 parts hash-verified
- All non-Pocket schedulers cut; 10% usage watch + daily lane armed
