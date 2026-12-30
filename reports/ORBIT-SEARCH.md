# Offline route discovery

`orbit.search.search(entries, query, limit=8)` returns ranked route IDs, descriptor availability, a short explanation, and input/output types. Inspect the selected contract and missing inputs before composing a plan. No query is saved. No candidate triggers execution. An empty list means that the host should clarify the request or name a route explicitly.

The English ranker normalizes Unicode, separates identifier words, weights uncommon terms, expands domain aliases, checks production vs reading intent and corrects unambiguous single edits. Scores are inventory-relative ranking weights. They are not probabilities. Exact IDs win even when unavailable. Unknown subjects and some external requests trigger abstention. Search is not a permission check. It can misunderstand negation, similar formats or unsupported requests. Descriptions must be trusted, bounded local metadata. Multi-turn history and long documents belong outside the 512-character query.

## Reproduce

```sh
python3 -IBS tests/test_orbit_search.py
python3 -IBS tests/benchmark_orbit_search.py
python3 -IBS tests/benchmark_orbit_search.py - < my-descriptors.json
```

The [receipt](receipts/orbit-search.json) includes every query, accepted ID, first three results from each ranker, elapsed times, descriptor digest, source digests and zero provider costs. The default comparison merges the 195 portable IDs and 83 offline IDs by name. The 76 shared IDs receive both descriptions, yielding 202 descriptors. Every descriptor was assumed available for this controlled discovery test. Timings include local index work per query and vary by machine.

| Task set | Method | First suggestion correct | Correct within first three | Abstained on unsupported prompts |
| --- | --- | ---: | ---: | ---: |
| Development | Original exact-word scoring | 18/41 | 27/41 | 2/7 |
| Development | Orbit | 36/41 | 41/41 | 7/7 |
| Later audit | Original exact-word scoring | 7/16 | 9/16 | 0/4 |
| Later audit | Orbit | 12/16 | 14/16 | 2/4 |

The original score comes from `ultra.runtime.ranked`, adapted to the same metadata. Both prompt sets were written by the implementer after seeing descriptors. Development prompts informed revisions. The later prompts were written after freezing the ranking rules. Neither set is independent user data. Only the preselected relevant IDs count. Additional reasonable alternatives can be penalized. The audit still misses newline-delimited JSON and perishable inventory in its first three. It also suggests tools for a pet appointment and watering plants. Inspect these failures before relying on a match. This measures route selection, not model reasoning or task execution. Extra local processing bought accuracy at a median of about 8 ms per audit query versus 2.5 ms for the keyword comparison.

## Offline Atlas

The packaged Atlas is a standalone HTML search and composition page. Its fast local substring filter is separate from the Python ranker above. The source template in `orbit/atlas.html` needs the descriptor array embedded at packaging time. Only embed reviewed descriptors and JSON-escape opening angle brackets in the serialized data. Availability reflects the build environment. No tool executes in the browser.

Search for `evidence.search`, add the step and fill its example on the Workflow tab. Do the same for `evidence.pack`. Under **Connect an earlier output**, choose `hits` as the input, then connect the first step's `hits` output. Replace sample data before using real results. Save the JSON, plan it and review its digest in the CLI. The page validates field types, references, JSON syntax, duplicate keys and disconnected steps. The Python runtime remains the authority for contracts and execution. Page reload clears edits. Exported JSON includes entered values.

To repeat the optional UI check on a system where Python Playwright and Chromium are already available, run `python3 -IB tests/test_orbit_search.py --atlas`. The test loads generated content directly into an offline headless browser. It uses the visible controls to build the two-step example at 390 and 1280 pixels, checks horizontal fit, compiles the workflow in Python and verifies that duplicate keys and a dangling step block export. Both sizes passed. This does not test a physical phone, native file downloads, the clipboard or browser permission to open local HTML. The normal Python suite needs neither dependency.
