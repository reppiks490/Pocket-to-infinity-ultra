# L07-V4-N — typed key-projection support drift

Offline ordinary-data diagnosis consumes actual original L07-B
fixed-child impact receipt and actual canonical-main L01 observed
schema drift on deterministic parent-key projection. Input exactly:
impact_request (unchanged B full parents_before,parents_after,children,
parent_keys,child_keys), impact_stdout_sha256 (exact B compact stdout
including LF), parent_key_schema_stdout_sha256 (exact actual original
L01 stdout, sorted JSON with its original spaces and LF). L01 input
is the two supplied parent arrays projected onto literal ordered
key positions named pos0..pos7, preserving absent vs null and
observed typed values; no raw key names or values are echoed. Missing
positions on both supplied sides explicit outside L01's observed
field union. L01 observed type/presence is not inferred requiredness,
coercion advice or causal attribution.

Three literal reviewed source byte length/SHA preflight checks before
activation, exact held buffers privately staged. Actual B fixed
namespace module invoked -s -B with staged cwd and reduced environment,
no user site or caller-selected module; B itself invokes fixed original
FK in that namespace. Actual original L01 -I -B CLI. Trusted installed
interpreter, stdlib, OS and workspace parents, not hostile sandbox.
No caller filesystem paths, arbitrary dispatch, providers or operations.

Reconstruct full original FK parent/child statuses, duplicate group
order and exact row-index witnesses internally using literal typed
tuple equality (bool/int/finite binary64 real/string; signed real
zero via hex), validate both complete B embedded receipts, input
digests, exact matrix and indices. Raw input row identifiers, names,
values, indices or identity labels never emitted. Independently
reconstruct entire L01 positional schema receipt and absent/null
rate directions with explicit zero-denominator uncomparable. Actual
B validates full supplied rows incl non-key fields before projection
qualification.

For each complete actual orphan, consider ONLY distinct complete
non-null typed parent keys. Duplicate complete target rows still
support a projection (not extra distinct support); their actual B
ambiguous status is not changed. Partially missing/null parent rows
lend no component support. If complete parent domain empty, classify
orphan_no_complete_parent, separate from unsupported components and
combinations, no fabricated subset evidence.

When complete parent domain nonempty, precompute supported exact
typed projections for every nonempty ordered component mask (up to
255). For a complete orphan, mark unsupported masks; retain precisely
inclusion-minimal unsupported masks (all proper immediate predecessors
supported, empty supported because domain nonempty). Minimum subset
size1 means at least one individually unsupported typed component;
size>=2 means every individual component supported separately but
combination not. Report anonymous per-side orphan reasons, minimum
size histogram (one entry per complete-domain orphan), all minimal
mask and cardinality histograms (can count multiple per orphan),
actual FK counts and diagnostic transition matrix over exact unchanged
supplied child order. Mask bit i refers only to ordered key position
i, not a row ID or value. Do not imply that missing combinations
should be added or that changing a component fixes a relationship.
No proposed replacement, identity inference, payload join/remap,
repair/cascade, real migration or source completeness/authenticity.

Falsifier: before parent tuples (A,1),(B,2), after (A,1),(B,3),
fixed child (A,2) orphan before and after. Original B status stays
orphan and L01 positional observed type/presence marginals unchanged.
Before minimal mask3 (both positions jointly unsupported), after
minimal mask2 (second position individually unsupported). Different
data quality diagnosis with no value coercion or proposed fix.
Additional fixture incomplete parents cannot lend component support,
actual duplicate/absent/null statuses unaffected; typed False vs int0
vs real signed zero remains exact; empty complete domain explicit;
three distinct inclusion-minimal size2 masks in one orphan. Boundary
actual 256 parents and 256 fixed children with 8 key positions.

Bounds: each array <=256 rows, <=64 fields, key arity1..8, 255
nonempty masks, worst-case per-side projection work bounded by
256*255 complete-key and 256*255 child membership probes, original
safe portable scalar/UTF8 limits plus L01's projected 4096 UTF8-byte
text constraint. Impact and L01 projected canonical input <=1MiB,
outer raw input <=1MiB+4096, producer stdout <=1MiB, output <=256KiB;
fixed 120s producer calls. Strict duplicate JSON keys/nonfinite,
malformed/stale inputs and overbounds fail closed exit2/no stdout;
missing/changed source exact DEPENDENCY_MISMATCH. Private staging
writes required. Hashes are reproducibility labels not privacy or
authenticity claims; synthetic authorized input only. No native
activation, deployment, registry or public source changes yet.

From fresh source extract:
    P=portable_lattice/l07/key-projection-support-drift
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_projection.py"
    for n in combination partial typed empty many-minimal; do
      python3 -I -B "$P/projection.py" < "$P/example-$n.json" | cmp - "$P/example-$n.expected.json"
    done

Ten distinct new methods, five exact CLI fixtures; independent direct
subset oracle and typed/empty/partial/duplicate/bound/no-raw-name
controls, 3 same-size altered source marker refusals. Initial
missing-entrypoint test-first red, subsequent full suite green.
Dependency suite counts not recredited. Locally preregistered, root
review before public claim or source write.
