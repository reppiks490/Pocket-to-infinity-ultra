# AQ12-V2 · Manual Navigation Migration Audit

Dependency-free local Python CLI + callable compares two structured manual versions using the actual AQ12-V2 compiler. Report section ID lifecycle, preserved anchors, title changes on same ID, direct parent/heading level changes, and newly broken/resolved internal reference evidence, unchanged known-broken links and added/removed reference multiplicity. No semantic prose comparison, document ingestion, external navigation, network or arbitrary markup. All samples are synthetic. Original #105 manual compiler/ZIP remain unchanged; this is an additive, separately packaged capability.

```sh
python3 -I -B navigation_audit.py < synthetic_versions.json
python3 -I -B test_navigation.py -v
```

Sample: old section removed, future section added; X title and parent change, Y parent/level change, four stable anchors preserved. Two retained reference occurrences newly broken, one newly resolved, one known broken and one unchanged resolved; two newly added broken occurrences and one removed broken occurrence. No inference that old IDs were renamed into new IDs.

## Request/schema

Exactly one UTF-8 JSON object with fields before and after, each in original compiler schema: title (literal nonempty trimmed printable string, ≤160 chars) and sections (array 1..120). Each section must have explicit id (lowercase ASCII letter followed by up to 59 letters, digits or hyphens), title, integer level 1..4 and blocks (0..20). Hierarchy starts at level 1 and cannot skip a level; IDs must be distinct. Blocks are exactly paragraph {type,text}, bullets {type,items}, or reference {type,label,target}; original literal length and list limits retained. Reference target must match internal ID grammar, so URL targets or arbitrary HTML block types refused. Literal text containing markup is escaped by compiler. Missing target is a diagnostic, not a schema error. No parsing or fetching hyperlinks supplied as content.

Input total ≤524288 bytes; each version's compact ASCII canonical JSON serialization ≤262144 bytes, matching original compiler byte cap conservatively. Duplicate JSON keys, nonfinite constants, bad encoding, unknown fields, unsupported schemas/hierarchy or missing/mutated compiler are refused with typed error, side (before/after) when known, exit 2. Normal results exit 0 even broken references. Callable compare(req) returns receipt or raises Refusal. No user content written to disk by CLI. IDs and block indexes may be sensitive; local private real-version audit requires separate authorization and must not publish the receipts.

## Actual pinned compiler, output evidence

Bundled manual_pinned.py is an exact byte copy of statically reviewed first-party source `portable_alpha_quarry/v2/aq12/manual.py` at commit `239f6e3998ad95a0e9de36dfd99fdb3f1789cf30`, SHA-256 `043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53`. No change to parent source. It is included to make this extension ZIP independently runnable. A bounded local read verifies the digest before executing only these exact reviewed source bytes; caller strings are data, never Python or markup execution. Missing or changed pin fails closed. Uses actual compile_manual result. HTML parser independently compares generated heading IDs and levels and link multiset against outline and resolved reference audit: heading anchors unique, all generated links equal TOC + resolved internal links, no broken/external href. Report counts explicitly track verification per version. Tests compare standalone original compiler CLI results for both paired fixtures, with independent expected section and reference changes (not inferred from rendered text).

## Comparison semantics

- Section identity is exact ID only. Added/removed IDs separate; same ID title change is rename; direct parent and level separately tracked; preserved anchor names and anchor changes recorded. Stable IDs are not reassigned or matched by title. Reparent can also change level. No matching removed ID to newly added ID (even identical title), no semantic comparison.
- Reference identity is exact source ID + target ID, not label or block index. For duplicate occurrences of same pair, compare multiplicities: min(before,after) retained; compare compiler state resolved/broken, track newly broken/resolved, known broken and unchanged resolved. Additional occurrences added/removed by status separately. These categories conserve counts; a newly added broken reference differs from a retained reference whose target disappeared. Block index arrays are evidence only, not identity. No inference distinguishing same-pair duplicate instances, label edits or movement across source sections.
- Compiler reports scopes include both TOC and internal-reference link verification. Broken references remain visibly diagnosed by original; this audit does not modify/rewrite source or target links. It reports navigation compatibility only, not rendered UX/WCAG, validity of external content, semantic text changes or actual user document state.

Original source and extension code remain separately indexed; package provenance and SHA256SUMS supplied.
