# L13-V3-D — same evidence cross-contract named-mask transport

Fixed synthetic offline diagnostic of **coupling** between two explicit
distinct scalar contracts, rather than B's per-row full reason turnover or
C's separate one-contract co-occurrence. No source changes, schema inference,
migration, remediation, risk score, causal/prioritized recommendations,
row decisions or future/truth claim.

Input exactly {evolution, evolution_sha256, rules, diagnosis_sha256}.
evolution is original L13-V3-B request with canonical base64 source bytes,
exact source and accepted-array SHA, old/new contracts, exact A receipt
digests. evolution_sha256 is full actual B receipt digest. rules is object
old/new of original C named issue rules; 1..8 each side. diagnosis_sha256
is object old/new of full actual per-side C receipt SHA. All canonical
object SHA use original UTF8 sorted compact JSON, no terminal LF, finite
values. Actual B recomputed on same supplied bytes; both actual C rederived
using same source and A receipts, binds original A/L01/L06/L16 receipts.
No external report/count table accepted. Exact differing contract digests
required; same name across both axes must have identical literal issue
triple. Side-specific names only describe caller-declared axes, no automatic
mapping or assumed correspondence. Each side's rule bit order is actual
C's sorted name order. Structural rule validity inherited from C.

Actual L16 independently classifies exact same bytes again; full accepted
physical roster (line ordinal, exact line SHA, parsed record) bound by source
and accepted array SHA, all accepted and rejected line ordinals accounted.
For each accepted physical row independently compute complete C and B
issue sets and reconcile exact agreement. A named mask + residual flag
on each side; residual true has one or more unnamed issues. Sparse transport
cells keyed by (old mask, old residual, new mask, new residual). All occupied
cells only, omitted possible cells have zero rows. Each cell includes exact
row count, old/new named/residual occurrence counts, first physical ordinal
and line hash, and actual validity transition class. First witnesses of
projected cells reproduce every actual C exclusive class (including zeros),
total old/new occurrences and all B validity transitions, changed violation
rows and persisted/resolved/introduced totals reconcile. Quarantine remains
separate; never counted as accepted or valid. Empty accepted scope gives
zero occupied cells, not 100% validity. No raw values, unnamed labels, or
complete issue sets output; explicit named rule labels/hashes can still be
sensitive, synthetic only.

Falsifier diagonal vs off-diagonal fixture: 4 accepted and all invalid
under both versions because required r is absent, with old named x-missing
and new named y-missing. Each version has identical named mask/residual
margins (2 named, 2 not named; residual true), and both B validity tables
all four both_invalid. When x/y missing on the same rows, occupied edges
(0,true)->(0,true) and (1,true)->(1,true), each 2. When missing on different
rows, edges (0,true)->(1,true) and (1,true)->(0,true), each 2. The coupling
is not recoverable from those margins; not a claim that full B reports
are identical. Named rule sets may also use shared names with same exact
triple. C's actual classes and B totals are separately verified.

Bounds inherited B/C/A/L16/L01/L06: raw source <=2MiB/10000 physical lines,
1000 accepted rows, 32 fields per contract, 128 combined observed/declared
fields, strict scalar UTF8/safe integer/finite real. D raw/canonical request
and output <=4MiB, maximum 1000 occupied cells (not dense 512x512 grid),
each axis <=8 rules. Sanitized stderr exit2/no stdout on malformed, stale,
caps or domain refusal. Successful diagnostic may describe invalid rows.

All six literal source length/SHA preflight BEFORE activating reviewed
B and C held exact bytes; B/C independently verify and compile original
A, A independently verifies/compiles exact three dependencies. The inherited
A loader deliberately rejects reusing its fixed private module names. D
requires all three absent, activates B, checks exact private entries are
B.A's retained module objects, releases only those newly created entries
and activates C independently; never replaces preexisting caller modules.
B retains strong references to its reviewed producer modules. Initial naive
double import failed closed; explicit fixed scope corrected and tested.
Trust interpreter/stdlib/OS and isolated execution, no hostile filesystem
or concurrent tamper defense. Fresh CLI -I -B recommended. No arbitrary
source/input dispatch. No registry/native/install/deployment.

11 distinct new test methods, 100 seeded independent direct mask transport
oracles, exact typed/unknown and quarantine/empty/ordinal controls,
256 occupied cells from 8 rules each side, wrong digest/conflicting names/
identical contract/invalid UTF8/duplicates/raw size refusal, six benign
dependency marker refusals. Two fixed exact diagonal/off-diagonal CLI
fixtures. Repeated B 17 methods/2 fixtures, C 8 methods/1 fixture, no
additional new credit. Test-first missing module red.

From fresh ZIP:
```sh
sha256sum -c portable_lattice/l13/contract-mask-transport/SHA256SUMS
python -B portable_lattice/l13/contract-mask-transport/test_mask_transport.py
python -I -B portable_lattice/l13/contract-mask-transport/mask_transport.py < portable_lattice/l13/contract-mask-transport/example.diagonal.json | cmp - portable_lattice/l13/contract-mask-transport/example.diagonal.expected.json
python -I -B portable_lattice/l13/contract-mask-transport/mask_transport.py < portable_lattice/l13/contract-mask-transport/example.offdiagonal.json | cmp - portable_lattice/l13/contract-mask-transport/example.offdiagonal.expected.json
python -B portable_lattice/l13/contract-evolution/test_evolution.py
python -B -m unittest portable_lattice.l13.contract-diagnosis.test_diagnosis
```
Claim #1 8256098090; #136 exact parent b4c6697f998796a501eaa84d6a2c446dc2b24c3b.
