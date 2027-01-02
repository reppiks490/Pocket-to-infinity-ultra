# L07 V4-I — verify one explicitly proposed hypothetical candidate binding

Fixed offline synthetic application of H's exact shared-terminal count
profile. Existence of a valid hypothetical injective mapping, even within
the caller's shared-terminal count interval, does not validate a
particular proposed mapping. This verifier checks only caller-supplied
proposal; never solves, constructs, selects, ranks, joins, mutates,
repairs, recommends or infers identity.

Input {profile_request,h_stdout_sha256,side,bindings}.
profile_request is the full original H request, expected SHA256 exact
canonical H stdout including terminal LF. side exactly before/after.
For compared H, bindings exactly 3 or 4 objects each
{child_identity_sha256,terminal_identity_values}; every explicitly
nominated original child digest exactly once. Terminal identity_values is
ordered raw non-null portable scalar tuple aligned to the original
terminal_identity_keys, exact type identity bool/int/finite real/string,
real hex preserving signed zeros, no coercion. Order of binding objects
independent, tuple field order literal. Need distinct terminal identity
tuples and membership in each corresponding child's own exact candidate
set. Unknown/duplicate/noncandidate/malformed refuses exit2/no stdout
rather than a partial result, not a claim no possible full mapping.
If H/F withholds, bindings must be null; output withheld with null share
count, not inferred infeasibility.

Nine exact reviewed original runtime paths at immutable #123
7c2063d55627c15787ff64d0373bfad20e976244, each literal bounded size/SHA
checked before privately staging held bytes. Actual H and F fixed CLI
recomputed from same supplied request; C actual full receipt recomputed
and pinned against original nested D explanation SHA (canonical no LF).
H recursively calls G/F and prior fixed source closure. No repeated
producer credit or caller-selected executable. Verify C actual bridge
ordinals and terminal candidate ordinals using direct typed child→bridge
and bridge→terminal lookup on supplied full tables, valid globally unique
terminal and bridge identities, original blocked actual status. Rebuild
complete candidate typed sets for all explicitly nominated group children
on chosen side; crosscheck F full terminal membership masks, counts,
minimal digest witnesses and all subset support counts. Candidate membership
compared using full typed tuples, not digest equality alone. Count proposed
members with group multiplicity>1 and require actual H full profile bin
positive. Report aggregate count and within/outside caller H shared-count
interval, valid outside is not automatic correction. No proposed identity,
raw value, child digest, candidate witness or individual mapping output.
Whole request digest not privacy/authentication proof; synthetic only.

Falsifier: exact H has one full distinct possible mapping. Swap two
globally valid terminal identities not appropriate to their own children;
noncandidate refuses despite positive H full count. Duplicate terminal
also refuses even when individually valid. Original known proposal uses
zero shared before and one after under H range[0,0], valid within vs
valid outside. Actual typed composite bool False/int0/real+0.0/real-0.0
distinct and wrong tuple order refused. Actual 256-terminal union/256
bridge rows bound, four children. All nine dependency marker refusals.
Seven test methods, three fixed CLI fixtures (within/outside/withheld).
Initial missing CLI red; later additional controls after implementation,
not blanket TDD. base.json and base-withheld.json exact prior H synthetic
fixture inputs for tests (not executable dependencies). No new upstream
test credit.

Inherited H/F/C caps including 256 rows per table,256 terminal identities,
4096 bridge and8192 terminal incidences, outer raw/canonical 1MiB+4096,
H/F and C narrower limits, fixed calls <=180s each and stdout <=4MiB+1.
Strict UTF8 duplicate/nonfinite refusal and original typed scalar limits.
Trusted runtime/OS/stdlib, not hostile-host sandbox. No real source data,
provider, network/install, registry/native/activation, merge/deployment.
Observed main4b675a95af455ea347fd87db9b169e8325baa289, local review only.
