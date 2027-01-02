# L18-V3-D: explicit single-group omission sensitivity

Exact offline conditional arithmetic; no actual source/group removal,
recommendation, source truth, reliability, dependence/independence inference,
measurement change or external action. Input original reviewed L18-V3-C
request, exact SHA256 of its canonical receipt, explicitly nominated list
of at most eight distinct declared existing groups, and target_k as a
canonical positive decimal string bounded by original group count.
Recompute actual C original and check receipt. Each nomination independently
omits only that group's supplied claims/crosswalk entries in a detached
hypothetical request; existing original bounds/context unchanged. C is
actually recomputed only with at least two remaining sources; otherwise
status unsupported_fewer_than_two_sources and all scenario metrics null.
Empty nominations valid. No scenario combinations or automated choice.

Direct Fraction endpoint and midpoint coverage on common ORIGINAL grid
(all closed points/open spans, <=255 atoms), independent of C sweep,
counts exact distinct represented group sets. Crosscheck original and
scenario C maximum count, every maximal region and its group membership,
crosswalk, input digest and context. Retain disjoint tied maximum regions.
Every target_k qualifying open span has qualifying closed endpoints;
return every maximal connected closed target region. On each original
maximum region, point/open atoms give exact surviving support and retained
at target flag; lost atoms are complements without misrepresenting open
differences as closed. Report retained or lost (generic partial flag,
though C maximum-region constant-group invariant means a single group
omission gives uniform support there). A target region outside original
max regions may exist if target is lower; when scenario maximum stays same,
its maximum regions cannot grow beyond original. If maximum falls, newly
maximal coordinates can appear. No source count mistaken for group count.

Falsifier: A/B at point0, C/D at point2. Omitting A leaves maximum2 but
loses original max point0; point2 survives. A second support example max
3 at 0, B covers [0,2], D at2; omitting one of the three groups gives
maximum2 at both 0 and2. Exact closed touching, same-group multiple
sources omitted, all/one remaining unsupported and no target region.
Independent exhaustive group-subset and one-source-per-group intersection
union oracle (small seeded 28 cases), no repeated test inflation.
Bound original 64 sources and 255 atoms; at most 9 C calls, 2 MiB strict
raw and canonical JSON, 4 MiB fixed output cap. Original C decimal,
label, same-context and duplicate-key limits inherited. No JSON numeric
tokens; target cardinality is string in input. Sanitized refusals exit2,
no stdout. Exact literal four source dependencies preflight all size and
SHA before compiling same-buffer C; reviewed nested C loader checks
its own closure, no arbitrary dispatch or cache activation. Trusted
entrypoint/interpreter and controlled extracted root required; concurrent
hostile filesystem/interpreter not guaranteed. No native integration proof.

Run from verified archive:
```sh
cd portable_lattice/l18/group-omission-sensitivity
python3 -B test_omissions.py
python3 -I -B group_omission_sensitivity.py < example.json | cmp - example.expected.json
```
