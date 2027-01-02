# Reconciliation of 2,333

Categories (disjoint by registry id, duplicate_ids = []):
- bound_routes 1,000 (707 local + 293 remote records; not in invoke_registry)
- native_connected 921 (`invocable_now_muse_native_or_connected`)
- invocable_now 345
- public_api_no_key 60
- activated_venv 7
Total 2,333.

## Duplicates / overlaps / multi-count
- Duplicate name groups: 67 (examples in reconciliation.json; e.g. mem0 x10, forget/remember/search/status skill records x6-7, jupyterlab extension plugin.json records, repository+frontier same repo pairs).
- Multi-record packages in invocable_now/activated: 290 records share a package entrypoint/smoke across 41 packages. Largest: mem0ai 73 records / 1 package smoke, jupyterlab 45, pydantic-ai 29, dlt 28, litellm 10, ruff 9. These are catalog/skill records pointing at one activated package — NOT 73 independently verified tools. Separate evidence per record does not exist in registry.
- Native/connected: 527/921 have empty entrypoint; 394 have connector CLI entrypoint (Vercel 170, Sugra 149, Figma 29, Runway 27, Descript 15, FLUX/Krea/Lovable/Replit leads 4). All require authorized Muse host + connected account; per-tool execution receipts are not in registry.
- Bound routes: route inventory evidence in source/EVIDENCE.md; per-route receipts only where reports name them.
- Public API: 60 keyless per registry; per-endpoint receipts only where phase-2 report names them (13 wired keyless verified live per ULTRA-PROGRAM: Firecrawl 3, CoinGecko 9, Scite 1).

## Corrected unique-capability estimate: 2,084
Method: bound unique names + native unique names + public-API unique names + invocable_now/activated collapsed by package (fallback name). This is an estimate, not proof each is independently functional: evidence classes in invocable-receipts.jsonl govern — 189 real-task synthetic smoke, 155 import/help/startup/construction, 8 missing receipt, remainder catalog/host/public-API without per-item receipt in registry.

## Requirements summary
- bound: local app runtime. native: authorized host + connected accounts (credits/paid unknown per service unless blocker states). public API: network, no key per registry. invocable_now/activated: isolated venv rebuild from source/activated pins; no keys/live trading authorized by activation; some need credentials for real use (blocker field per row).
