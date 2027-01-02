# Actual fixed V/R common-survey compiler interoperability

This evidence independently composes the existing L06-V and L10-R compilers as two actual consumers of the same literal synthetic survey input, not the same panel. No product code changes. Eighteen exact runtime source paths (184,476 bytes) plus three existing synthetic fixture files are pinned; all 21 direct locators rechecked against eleven immutable Git trees.

Materialize the exact SOURCE_PINS.json runtime and fixture paths from their immutable refs into a fresh repo-shaped directory. Put this evidence directory at evidence/lattice/l06/survey-compiler-interop/ and run from that root:

    python -I -B evidence/lattice/l06/survey-compiler-interop/verify_interop.py | cmp - evidence/lattice/l06/survey-compiler-interop/actual.json

The fixed V input supplies literal before/after survey records, analysis rows, explicit ordinal permutations and parent report. R consumes those same literal survey requests; two explicit singleton cohorts preserve the declared survey→analysis map. The R panel is a different already-published synthetic panel and the caller links intentionally remain empty: no source correspondence is inferred. Actual before and after parent survey-flow, missingness, availability and disposition stage request/stdout hashes and byte lengths agree exactly between V and R (eight actual comparisons). Flow and missingness stay identical while swapping the explicit analytic map changes availability and disposition hashes; the literal parent claim hash remains unchanged. Both R reports retain two unmatched survey rows and two unmatched panel roster rows, zero linked rows, and exact parent/cohort report matches. A wrong after-cohort analytic projection refuses exit 2 and no stdout. This compares receipt domains without equating unrelated panel scopes or inferring survey identities.

Result contains only digest and anonymous comparison evidence, no raw records or compiled request envelopes. No changed product code, no population inference, native integration or deployment. One new composed acceptance check and negative, zero new functional method/fixture credit in source totals.
