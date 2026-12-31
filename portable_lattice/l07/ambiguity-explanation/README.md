# L07-V3-C — exact declared chain ambiguity candidate explanation

Fixed synthetic offline follow-through to exact L07-V3-A two-hop
child→bridge→terminal FK and L07-V3-B two-snapshot chain impact. A correctly
withholds the terminal when a child matches multiple bridge rows, regardless
of candidate agreement. B compares only actually reached unique rows. This
complementary diagnostic enumerates ALL explicit ambiguous bridge alternatives
and their corresponding terminal candidate row ordinals, on both supplied
snapshots. Actual blocked status is unchanged. Distinct from L20-B2
caller-chosen conflict resolution/mass→chain effect and L02-E hypothetical
choice influence. No candidate choice, join, row repair/mutation, cascade,
inferred identity, permission, source authenticity or external source truth.

Fixed input {impact,impact_sha256,bridge_identity_keys}: impact is the entire
original B request with children, child_identity_keys, terminal_identity_keys,
child_keys, bridge_keys, bridge_parent_keys, parent_keys, before/after each
exactly bridges and parents. impact_sha256 is SHA256 of the full actual
original B report canonical ASCII JSON sorted compact keys, no LF. Actual B
is recomputed and bound to digest; independent actual A on both snapshots
must match B underlying digests and counts. Never accept external row/group
ledgers. Explicit bridge_identity_keys is a separate ordered 1..16 key list
for physical bridge row declared identity, not the possibly duplicated
FK lookup key. B requires complete unique child declared typed identity.
Bridge and terminal row identity status complete unique/ambiguous/absent/
null separately classified against entire relevant snapshot; no uniqueness
inferred if absent/null/duplicate. Identity digest included for complete
typed tuple even when ambiguous; null for absent/null. Ordinal is 0-based
original array index, scoped to supplied snapshot and actual receipt digest,
not globally stable row ID. Digests are not privacy, authenticity or
substitutes for exact equality. Typed comparisons use full tuples, bool/int/
binary64 real distinct, signed real zero distinct, literal string no
normalization. Lexical decimal representation is not preserved beyond
original Python JSON parsing semantics.

Independent explicit typed key index enumerates every matching bridge row for
each child whose first-hop status is ambiguous ONLY; each bridge's actual
second-hop status and all terminal candidate indices independently matched
against actual A group parent_indices / unique parent_index / no-match status.
Other first-hop states, including unique bridge with ambiguous terminal,
remain in actual A counts but are outside this candidate explanation.
No partial selection; no actual bridge index or terminal index/identity
becomes available when first-hop ambiguous. Candidate ordinals are labeled
candidate_*, not resolved row. For each ambiguous child/snapshot:
- convergent_unique: every candidate bridge has exactly one terminal
  candidate, each such terminal has a complete unique declared identity
  across FULL parent snapshot, and all refer to the same exact typed nominal
  identity. Still actual blocked_upstream.
- divergent_unique: every candidate bridge similarly has one uniquely
  identified terminal, but two or more distinct typed terminal identities.
- unresolved_path_or_identity: at least one candidate bridge path has
  absent/null/orphan/ambiguous terminal lookup or a candidate terminal
  declared identity absent/null/ambiguous. Even when all observed complete
  candidates have the same nominal key, cannot conclude convergence.
Separate flags all_paths_have_candidates / all_candidate_rows_same_complete_identity
require all paths have at least one candidate, every candidate ID complete,
and latter exactly one distinct complete identity (can be duplicate, thus
unresolved). Distinct complete terminal identity count excludes absent/null,
not a count of actual selected terminals. Terminal candidate incidences
repeat across distinct bridge paths and children; neither deduplicated
terminal count nor actual reached count. Per-child hop/status counters and
candidate ordinal array lengths reconcile exactly; per-snapshot class counts
conserve actual ambiguous first-hop children. No row values or raw key
tuples/payload emitted, only typed declared identity SHA and ordinals,
input/receipt SHA and structural counts. Hashes may still disclose sensitive
information; synthetic test labels only.

Inherited actual B and A optional API structural limits: at most 256 rows
per child/bridge/terminal table each snapshot, 64 flat scalar fields, 16
ordered distinct fields per key, field names <=256 codepoints, bounded
strings <=4096, exact safe JSON integer and finite binary64; all rows and
all non-key payload fields validate. Actual B combined nested pair-work cap
524288. New raw/canonical request <=1MiB (inclusive), output <=4MiB,
total candidate bridge path incidences <=4096 AND total terminal candidate
incidences <=8192 ACROSS both snapshots; fail closed before materializing
out-of-budget child candidate paths (no truncation/partial output).
CLI duplicate JSON keys, malformed UTF8/nonfinite/type/identity/digest,
overlimit fail sanitized stderr and exit2 no stdout. Valid outcome exit0
is diagnostic, not permission to resolve.

All three exact literal immutable dependency sizes/SHA checked before
activation; compile held exact B bytes from fixed path; reviewed B's own A
and A's FK loaders independently preflight and activate exact copies, no
module search, cache or arbitrary caller-selected code. API rechecks files.
Trusted runtime, interpreter, stdlib/OS and source entrypoint required;
not a hostile runtime sandbox or concurrent filesystem tamper protection.

From fresh extracted source ZIP:
```sh
sha256sum -c portable_lattice/l07/ambiguity-explanation/SHA256SUMS
python -B -m unittest -v portable_lattice.l07.ambiguity-explanation.test_ambiguity
python -I -B portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py < portable_lattice/l07/ambiguity-explanation/example.json | cmp - portable_lattice/l07/ambiguity-explanation/example.expected.json
```
Actual fixture uses three children before/after, each with duplicate bridge
lookup key. Before path two candidates same terminal→convergent_unique, next
two distinct terminals→divergent_unique, third orphan plus match→unresolved;
after changes first to distinct terminal and others unchanged. ALL actual A/B
first hops ambiguous, terminals blocked; no joined payload. 8 methods, 100
direct independent nested-loop typed-key oracle scenarios (binary64 struct
bytes) across both snapshots; signed-zero/bool/int/real composite distinctions,
unresolved terminal duplicate identity, duplicate terminal lookup and
no-selection controls, actual B and A CLI receipts, exact candidate boundary
8192/8448 and bridge path boundary4096/4224 through actual CLI (accept/refuse),
pin marker/missing controls, malformed transport/refusal and no raw value.
No extra credit repeated A/B. Claim #1 8255285900; #123 exact parent
adf36ce1ea02509de88fc3325d49b178c1526fd2; main at claim
0bcc074ff0f2324b7a62b0a78949816978a2679d. Source-only; no native, registry,
production, install, external writes, merge or deployment.
