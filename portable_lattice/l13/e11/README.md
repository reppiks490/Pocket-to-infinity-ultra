# E11 / L13-C · exact chunk-count receipt to accessible dictionary delta

A fixed standard-library offline composition of reviewed L01-B chunk-count merge (with original L01 schema drift) and L13-B dictionary delta (with original L13 renderer). This takes **count receipts, not source records**, and independently supplied dictionary declarations for each snapshot. No provider, source activation, inferred type/requiredness, schema migration or source completeness claim.

## Run from a clean SHA-verified source extraction

```sh
sha256sum -c portable_lattice/l13/e11/SHA256SUMS
python3 -B -m unittest -v portable_lattice.l13.e11.test_chunk_dictionary
python3 -B -m portable_lattice.l13.e11.chunk_dictionary < portable_lattice/l13/e11/example.json
python3 -B -m portable_lattice.l13.e11.chunk_dictionary < portable_lattice/l13/e11/example.json | cmp - portable_lattice/l13/e11/example.expected.json
```

API: `report(spec)` with exactly these four keys:

- `expected_chunk_ids`: nonempty list of up to 32 exact unique declared IDs.
- `receipts`: one consistent, digest-valid reviewed L01-B count receipt for each declared chunk; no unknown, omitted or duplicate IDs. Each receipt contains before/after row counts, per-field profile counts and input/receipt SHA-256, never raw source rows. Use original L01-B's reviewed receipt producer separately on authorized synthetic input if needed.
- `before_fields` and `after_fields`: independent lists of literal dictionary declarations with exact fields `name,type,description,required` and optional `unit`; required is boolean, missing and explicitly empty unit differ. Exact original L13 renderer requires 1–128 declarations on **each** side, so entire empty dictionary sides are refused instead of inventing placeholder metadata. Individual fields may be undeclared on sides where not observed; declarations absent from both sides and all observations are not invented.

The source/domain constraints follow the pinned tools. Each merged snapshot ≤1000 supplied rows and merged observed field union ≤128. Each declaration name/type/unit ≤128 UTF-8 bytes, description ≤4096, portable non-control text; name/type/description nonblank. A field name observed by L01-B that cannot be explicitly represented by L13's portable dictionary contract is refused, never normalized. All observed field IDs, **including present null-only fields**, must be declared on that same side. Missing per-side declaration is allowed only if no occurrence on that side. Raw/canonical input ≤2 MiB, each projected dictionary input ≤256 KiB, combined delta input ≤512 KiB, result ≤8 MiB. Input transport forbids duplicate JSON keys, nonfinite and fractional numeric tokens, invalid Unicode and malformed envelopes. No raw source values may enter this schema.

## Semantic distinction

After pinned merge, independently aggregate explicit null and nonnull typed counts from every validated receipt. When a field is absent from a chunk profile, it contributes zero presence; absent count is total supplied rows minus presence. Verify the full merged result, declared inventory, count conservation, and original source/result digests. For every declared field on each side, project L06-style `column,denominator,absent,null,observed,unobserved`, where observed means **nonnull**, unobserved means absent + null. A declaration never seen is all-absent for supplied nonzero row denominator. Zero rows yield no observation/rates, not even a claimed zero absence rate. Individual unavailable declarations are separate from available all-absent observations. Null-only observed fields are present despite zero nonnull values. Contract required/type remains supplied metadata and observed required remains separate.

Only after all receipt and metadata checks run pinned L13-B delta; independently reconstruct metadata changes, exact Fraction directions and unavailable/zero-row distinctions; verify structured output, count partitions, original renderer receipt hashes and actual static HTML/text digests. Input and stage canonical SHA-256s bind the precise supplied inputs/outputs; no authenticity, disjointness, source completeness or deduplication inference. Distinct declared chunk IDs may still describe overlapping or duplicate source content. Full declared receipt inventory verification certifies only supplied inventory consistency.

Outputs: counts, declared inventory and hashes, per-side projection with explicit observation-state classification, original pinned dictionary delta JSON/HTML/plain text and exact stage hashes. Original static HTML renderer escapes all field and declaration text; plain text is tab-separated inert text, JSON is a data transport (do not embed raw JSON into HTML script context). Metadata and chunk IDs may be sensitive even without raw records; hashes are not anonymity. Use synthetic or authorized non-sensitive inputs; do not publish confidential metadata or archives.

## Actual fixture and tests

Two chunks produce four before and five after supplied rows. Four declarations each; three actually observed per side; dictionary status common 3, introduced 1, removed 1. The temperature example: absent 1/null 1/nonnull 2 before, absent 2/null 1/nonnull 2 after. A never-seen declared field is all-absent in both nonempty snapshots. A removed declaration is unavailable after, distinct from an available all-absent field; supplied required/type/unit declarations remain separate. Literal `<script> & "literal"` is safely escaped in static HTML and retained as plain text.

Seventeen actual unittest methods pass, including 81 independent synthetic small two-chunk state grids inside one method; exact 32 chunk/1000 aggregate row boundary, 1001 refusal, count/digest tampering, null-only undeclared refusal, zero-row and unavailable distinctions, metadata/declaration changes, count-only privacy, receipt identity vs disjointness, injected merged/delta invariant corruption, and actual CLI malformed/oversize refusal. No test count is inflated by enumeration subcases.

Base a95d82db1019157b0c17f49c13caba6b03be8b21; parent L13-B PR #136 head bb7d2d7b208b0ecdc0d40858b077682f2e902456; L01-B PR #72 head 3ef5a8c02434e301408dc170a199c031151f17fc; claim #1 comment 8245340253. All four precise dependency source bytes verified against the exact immutable source ZIPs and independently checked against remote Git blob identities. Original sources unchanged.
