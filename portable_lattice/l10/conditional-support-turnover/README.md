# L10-V4-I · Conditional support turnover between explicit assumption windows

Fixed synthetic offline comparison of two eligibility-count interval
conditions on the same exact two-wave survey model. G gives conditional
hypothetical support for one window, H tests explicitly nominated pair
membership, D changes thresholds. Here only caller-supplied cardinality
intervals change; compare overlap of hypothetical assignment sets
separately from overlap of distinct jointly-defined two-metric change
coordinates. Same support can hide entirely different hypothetical
assignment sets. No actual eligibility, assignment, actual rate values,
population analysis, probability, weights, recommendations, selection,
optimization or external source claim.

## Practical example

Two waves with one fixed eligible respondent and one explicit shared
unknown bit. Both are invited and record none in both waves. The two
metric groups are invited-eligible complete and eligible nonexcluded
recorded response; thresholds unchanged. Compare explicit shared count
[0,0] versus [1,1], with before-only/after-only count [0,0] each.
Two disjoint hypothetical cases: old chooses no unknown eligibility,
new includes it. Both windows have the same single jointly-defined
change pair (0,0), BUT zero shared assignments. The whole fixture
example.same_pairs.json includes actual G receipt pins and all nested
F/C/B/A source request pins. Alternate example.different_pairs.json
has shared unknown complete after rather than none; then old/new
pair supports also differ. Neither example says who is really eligible.

## Contract

Input exact {old_request,new_request,old_stdout_sha256,new_stdout_sha256}.
Both requests original G {profile_request,profile_stdout_sha256,
eligibility_count_intervals}. Require canonical byte-exact same nested F
profile request, same F receipt pin, including complete exact C model,
ordered two metric groups, literal thresholds and B/A pins. Only three
explicit inclusive integer cardinality intervals may differ, ordered
shared unknown, before occurrence, after occurrence. Valid windows
0..12; empty condition valid and distinct from zero denominators.
Actual G CLIs executed for both requests and exact raw stdout SHA
including LF verified. All eight literal runtime source buffers
same-byte length/SHA preflight before private staging, only exact
G fixed executable path; nested F/C/B/A checked reviewed loaders
unchanged. No user-controlled path/code/dispatch. Trusted host,
interpreter, stdlib; not sandbox.

Independent enumeration once of three explicit shared/occurrence
unknown groups (max12 bits): use selected ID sets internally and
direct per-wave fixed eligible, invited, complete/nonexcluded
recorded-response set intersections. Compute exact Fraction before/
after/change values and unchanged threshold conjunction, distinguish
undefined (both wave denominators required). Each hypothetical
combination qualifies in old, new, both or neither window. Reconcile
both entire actual G support summaries (coordinates exact extrema
and counts, status, joint pass/fail/undefined, strata count and
joint-defined marginal/Cartesian support) to independent results.
No raw IDs, concrete bits, assignments, rate values or pair lists
emitted. Counts are combinatorial, not probabilities.

Output:
- old/new G exact status (empty_condition, joint_undefined_only,
  partial_joint_defined, joint_defined);
- common/old-only/new-only hypothetical assignment counts and outside
  both count, same exact assignment support Boolean;
- same partition among jointly defined, undefined, threshold pass and
  threshold fail assignments; undefined never merged with fail;
- common/old-only/new-only distinct jointly-defined change-pair count,
  same exact pair support Boolean (can both be empty; status explicit);
- old/new respective assignment multiplicities on common and side-only
  pair support. Same pair tuple may occur under different assignments,
  so common pair mass is not shared assignment count.
  All overlaps preserve anonymous mathematical model only.

Limits original G ≤12 linked/occurrence bits/4096 hypothetical cases,
125 strata, ≤5000 roster, exactly two ordered metric groups and original
threshold constraints. Each G request≤1048576+2048 canonical bytes,
wrapper raw≤2102272 inclusive, output≤1048576, fixed 120s timeout for
each actual reviewed G invocation, original nested limits remain.
Strict duplicate key, malformed UTF8, noncanonical int 0..12,
float/nonfinite, stale receipt or source drift refuses exit2 sanitized
stderr/no stdout. No arbitrary imports, installs, providers/network,
actual data access, native/registry/merge/deploy.

From clean extraction:
    P=portable_lattice/l10/conditional-support-turnover
    sha256sum -c "$P/SHA256SUMS"
    python3 -B "$P/test_window_turnover.py"
    python3 -I -B "$P/window_turnover.py" < "$P/example.same_pairs.json" | cmp - "$P/example.same_pairs.expected.json"
    python3 -I -B "$P/window_turnover.py" < "$P/example.different_pairs.json" | cmp - "$P/example.different_pairs.expected.json"

Ten actual new methods, four seeded independently per-wave Cartesian
shared-equality/Fraction set controls, reverse old/new symmetry,
same-window, mixed undefined versus empty, actual full4096 model with
[2,2,2] exact conditioned216 vs all4096, stale/shape/wire and benign
changed source refusal. Two new exact CLI fixtures. Upstream G/F/C
methods not recredited. Original immutable G archive SHA
8682e6a54e78fa8c6ae3cdacc93d001737f28e3d4f993ddf3d88dd5df27c807c.
Origin #138 374075d5b92831ee4b6d616e0903e3b2a19a36d2, source dependency
copies embedded only, no prior candidate overwrite.
