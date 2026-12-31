# AQ12-V2 explicit internal-reference repair
Offline Python 3 standard-library CLI; no network, deployment, HTML input,
external links, active redirects, semantic matching or original document writes.
 `python -I -B reference_repair.py < example.json`
 accepts exactly {apply:true, old, new, mappings}. The boolean must be literally
 true; there is no automatic repair. Old/new are original structured manual
 compiler requests (title, section IDs/levels/blocks); mapping edges are exact
 section IDs {from,to}, not fragment strings. Both input versions must pass the
 exact pinned original compiler; the pinned prior anchor-migration tool validates
 old-only sources, unique immediate destinations, valid terminating chains and
 rejects cycles, collisions, unknown targets and existing-anchor source overwrite.
 Multiple old aliases can share a final live anchor only via valid explicit chains.

The new manual is copied in memory and returned as a new structured JSON object.
 Only reference blocks that are compiler-confirmed broken AND whose missing ID
 is explicitly mapped are rewritten to the validated final current ID. Labels,
 section titles/IDs/order/levels, paragraph and bullet blocks, and other
 reference blocks are preserved. Every rewrite lists source ID, zero-based
 block index, original and final target. Unused mapping sources are reported;
 this includes chain intermediate sources not directly referenced. Remaining
 broken links are visible after repair. No inferred rename by title, no fix for
 unmapped targets, no mutation or repair of source files. If there are no
 applicable repairs, return unchanged copy and zero repairs. Existing source
 manual does not become an alias or active redirect.

Actual pinned compiler before/after verifies exact outline/TOC, expected
 ordered reference-audit records and count conservation. The example repairs
 three of five broken reference occurrences; two intentionally remain broken,
 one initially resolved reference stays resolved. Compile returned `manual`
 separately using original compiler if desired:
 `python -c 'import json,sys;print(json.dumps(json.load(sys.stdin)["manual"]))' < example-output.json | python -I -B manual_pinned.py`.
 No active HTML is accepted, generated, deployed or written by repair CLI.
 Compiler renders internally for verification. No browser/WCAG claim.

Bounded input: 524288 bytes total, 262144 bytes compact ASCII JSON per original
 or repaired manual, original max 120 sections and 20 blocks, 120 mapping edges.
 Strict valid UTF-8 JSON, duplicate key refusal, no nonfinite constants, no
 unsupported fields/markup/URLs, source and target ID constraints from pinned
 tools. All invalid requests fail closed exit2 fixed stderr JSON, no stdout.
 Both pins verified individual size and SHA before executing only previously
 reviewed first-party bytes; missing/altered pin fails closed. Their exact
 source locations are documented in HANDOFF.md. Do not run on private documents
 without separate authorization; never publicly publish them or their receipts.
 Run `python -I -B test_repair.py -v` and `sha256sum -c SHA256SUMS`.
