# AQ15-V2 · Saved Scenario Comparison Companion

Standalone offline comparison of two explicitly saved typed materials-scenario assumption sets using the exact reviewed AQ15-V2 first-party scenario model. This additive package leaves original single-workbench #115 untouched. Fictional defaults; no network, browser persistence, external files, formulas or arbitrary data dispatch.

## Local use

Open self-contained `index.html` locally if your host permits it. Both labeled panels accept title, comma-separated quantities, unit-cost cents and batch counts, fixed cost cents. Save slot A and B explicitly in page memory. Edit a panel to discard that slot's saved copy and all stale outputs. Compare once both saved; view status-labeled responsive horizontally scrollable table; local numeric-only CSV and JSON download buttons use fixed filenames. Reload loses slots. No remote resources, localStorage, external upload, or server. CSS uses responsive breakpoints and 44px controls; actual browser interaction, mobile layout and downloads are unverified (not a WCAG claim). No live site/deployment or browser policy bypass.

Model/CLI standalone execution (Node 24.24.0 verified):
```sh
node compare_cli.js < synthetic_pair.json
node compare_cli.js --csv < synthetic_pair.json
node test_compare.js
python3 -I -B build.py
```
The last command regenerates index.html from the pinned model, compare.js, ui.js and template, with exact inline script SHA-256 CSP. The module exports compare(request), toCSV(result) and prepare(assumptions). No dependencies beyond Node builtins for CLI and Python stdlib for build.

## Typed contract, keys and ambiguity

Input exactly {before,after}; each assumption object follows pinned model fields title, quantities, unit_cost_cents, batches, fixed_cost_cents. Integer-only numeric JSON inputs, title literal nonempty trimmed ≤100 code points; quantity 1..100000, unit cost cents 0..10000000, batches 1..1000, fixed cents 0..100000000; axes each 1..30 and original Cartesian product ≤500 per side (including duplicate positions), output union ≤1000 distinct keys. Underlying exact cents results use model's safe-integer bound ≤999999999999999. No cross-currency comparison or advice. UI uses pinned strict comma-separated nonnegative whole number spelling. Invalid/unsupported bounds refuse; CLI 1 MiB UTF-8 JSON input, duplicate object members/authentically malformed JSON refused, nesting cap 32. Node CLI exits 2 with typed invalid_request/input_limit; ordinary comparison exits 0 even ambiguity. No input supplied as executable code.

Key = exact tuple (quantity_per_batch, unit_cost_cents, batches); fixed cost is an assumption changing the comparable total, not a key. Never match sequential scenario numbers (axis order changes those). Deterministic numeric tuple ordering. For unique occurrence in both sides only, report matched totals and exact integer-cent delta after−before. Unique keys on only one side are added (B only) or removed (A only); no absent-side zero substituted and no delta.

Repeated axis values make Cartesian keys ambiguous. Unlike original single model, which rejects duplicate axes, this companion validates deduplicated axes with original model and accounts for original multiplicities. A key with count >1 on either side is labelled ambiguous, neither side amount nor delta selected; occupancy counts reported. Original product and axis limits still enforced before deduplication. Nonambiguous other keys can safely compare. No arbitrary first-wins duplicate matching. Counts distinguish union categories, not number of axis entries or invocable tools.

Example: fictional A quantities 2,4, unit 10 cents, 1 batch and fixed 5; B quantities 4,6, same unit/batches, fixed 8. Key 2 removed (25 cents), key 4 matched (45→48, delta +3), key 6 added (68 cents). CSV only fixed headers and integer or blank cells (blank means unavailable, never zero): numeric status_code 1 matched, 2 added, 3 removed, 4 ambiguous. JSON includes typed assumptions as literal values, rows and counts. No title or user text in CSV. Result example files byte-replayed in tests.

## Source provenance and scope

model_pinned.js is exact reviewed first-party `portable_alpha_quarry/v2/aq15/model.js` at original #115 head `6b8dddaffe9a92812bd21b530ab2b3ce62797202`, SHA256 `571b8a3b030ad41d08d60018a26f90949f429b454694643ca1bf149d56e93503`. This separate standalone package copies unchanged source; Node module verifies pin before loading; build validates digest before inlining. Original model unchanged and retains earlier tested AQ10 parity. Companion tests compare actual pinned model totals by typed key on four paired fixtures and independent expected results, signed deltas, ambiguity both sides, bounds, duplicate JSON and pin refusal, CSV and replay, static label/CSP/policy checks. Separate UI does not prove browser/phone interaction or downloadable artifacts through a real browser; verified actual Node CLI and numeric outputs only, static browser source checks and deterministic build. No private scenario inputs or network requests; user-local real inputs remain separate.
