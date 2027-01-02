# L08-B — two-stage typed crosswalk composition

A fixed **A → B → C** composition over two caller-supplied explicit
versioned categorical crosswalk specifications. Run exact reviewed L08
audit independently for each selected version, require both selected
audits valid and nonempty, independently reconstruct selected edges,
and require exact typed equality of the first target vocabulary and the
second source vocabulary. Emit each A→B→C witness, final A→C mapping,
actual cardinalities, three levels of group collapse, and an inverse
only when the final composition is genuinely bijective. No category
identity is inferred or guessed, no fuzzy matching and no version
fallback. Committed data is synthetic.

## Run

From the self-contained source ZIP's extraction root, Python 3.10+
standard library (verified here on 3.12.16):

```sh
sha256sum -c portable_lattice/l08/compose/SHA256SUMS
python3 -B -m unittest -v portable_lattice.l08.compose.test_crosswalk_compose
python3 -B -m portable_lattice.l08.compose.crosswalk_compose < portable_lattice/l08/compose/example.json
python3 -B -m portable_lattice.l08.compose.crosswalk_compose < portable_lattice/l08/compose/example.json | cmp - portable_lattice/l08/compose/example.expected.json
```

API `compose(a_to_b,b_to_c)`. CLI strict UTF-8 JSON exactly containing
the two keys a_to_b and b_to_c. Success exit 0 and sorted compact ASCII JSON
+ LF; invalid/mismatch/bound input exits 2 with fixed stderr, no stdout.
Integrity failures likewise fail closed. Each stage is exact original
L08 spec with source_vocab, target_vocab, selected_version, cardinality
(one_to_one or many_to_one), and edges (source/target/version objects).
Only explicit nonblank selected versions are evaluated for composition.
Unselected historical audits remain independent; their invalid-count
and complete audit hash are disclosed but they are never used or allowed
to repair a selected audit.

## Typed identity, receipts and output

- Both selected L08 audits must assert valid, present, nonzero selected
  edges, complete declared source and target coverage, no unknown,
  missing, duplicate, ambiguous or inverse-cardinality violations. The
  wrapper independently checks selected edges and audit count/coverage
  consistency, including cardinality. A missing/zero selected stage,
  empty vocabulary, mismatch or invalid audit refuses; no partial mapping.
- Exact B equality compares typed-category sets. Categories are bool,
  integer, finite binary64 real or literal string. True, 1, 1.0 and "1"
  are distinct; signed real zeros (0.0 and -0.0) have the **same** real
  category, normalized to positive 0.0 exactly as L08. Unicode stays
  literal; no normalization. Binary64 values are parsed floats, not
  original decimal lexemes. Input numbers are never coerced to strings.
  Output categories use explicit `{"type":"boolean"|"integer"|"real"|"string","value":...}`
  wrappers, retaining identity even for consumers that otherwise erase
  JSON integer/real distinctions. Output typed keys sort by type tag,
  then natural order within tag; source vocabulary and edge order do
  not affect the result.
- stage_audits: selected explicit version, declared cardinality, valid
  and selected-version-present flags, selected receipt, other-version
  count and invalid-other count. full_audit_sha256 hashes complete
  actual L08 report (all versions) canonical compact ASCII JSON without
  newline. Unselected edges never enter mapping. Case-sensitive version
  labels carry no inferred chronological ordering.
- witnesses: exactly one source/middle/target path per declared A
  category. final_mappings: exactly one source/target pair per A. All
  declared C categories covered because each selected stage is total and
  surjective over its declared vocabularies. Counts refer to supplied
  declared vocabularies only, not an external universe.
- cardinality: each declared stage mode and actual one_to_one vs
  many_to_one, and actual final mode. A declared many_to_one stage may
  still be actually bijective; inverse is a sorted C→A list only if
  actual final mapping is bijective, otherwise null.
- loss_groups: for a_to_b, b_to_c, a_to_c, list targets with more than
  one distinct source category and exact typed source list/multiplicity.
  category_reductions: size(A)-size(B), size(B)-size(C), size(A)-size(C).
  Independent conservation checks sum group (source_count-1) to each
  reduction and stage reductions to final reduction. This is **category
  collapse**, not data-value loss measurement, entity identity linking,
  classification accuracy, or source completeness.

## Bounds, verification and provenance

Input CLI cap 1MiB UTF-8; direct API compact canonical input cap 1MiB
after original L08 validates bounded stage schema. 1–256 categories
per vocabulary, at most 2,048 input edges per stage; L08's 32-version
bound, 512 UTF-8-byte category strings/version labels, 2,048-bit
integer magnitude, finite reals, strict duplicate JSON property refusal
and no nested/null category all apply. Output cap 2MiB. Original L08
validates **all** version structures, even though only selected version
audit validity is required. No version-specific dispatch or arbitrary
code execution. Categories may be confidential; only synthetic fixtures
are committed, and no private or real provider data output is claimed.

Base `b5a2ec877391b710e84a3487b6f91e3673b2d107`, issue #1 claim
8244695900. Exact L08 #122 parent `6fd3a441282d55a723e9ed238130b552c9013377`,
crosswalk.py SHA-256
`c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee`
(6,323 bytes), independently extracted from L20 source ZIP SHA-256
`795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f`.
That exact reviewed dependency is pinned by size and SHA-256 before
use and unchanged in ZIP. Use a trusted Python runtime/import environment;
pin checks are integrity checks, not a sandbox. E04's one-stage
mapping-qualified row reconciliation remains separate; this is a
category-level two-stage composition witness. Tests include independent
exhaustive 22 small surjective compositions (one test method, not 22
separate methods), typed collisions, signed zero, true bijection,
unknown/missing/ambiguous selected refusal, maximum bounds, real CLI
and injected audit discrepancy detection.

New project-specific standard library implementation; no copied
third-party code, dependency, network, external action, registry change,
deployment or entity/source identity inference. Owner's release/licensing
decisions apply. Repo-native operation requires the exact original
dependency present; stand-alone ZIP does not establish live route
integration. Next: shared integration lead independently read back source,
replay tests and decide integration.
