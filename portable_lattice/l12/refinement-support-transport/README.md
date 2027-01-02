# L12-M — staged panel-refinement support transport

This fixed offline consumer turns **3–5 explicitly supplied, increasingly refined snapshots of the same synthetic panel model** into two anonymous typed tables of hypothetical support counts. It is useful for a review process that wants to preserve exactly when a mathematical condition stopped being attainable, rather than just the final count. It does not determine actual eligibility, choose a completion, infer a missing record, propagate a supplied fact through equality groups, estimate population rates, assign probabilities, or claim external authenticity. The original L12-L pairwise audit and L14 transport are unchanged.

## Input and use

From the extracted source root, run:

    python3 -I -B portable_lattice/l12/refinement-support-transport/refinement_transport.py < portable_lattice/l12/refinement-support-transport/late-loss.json

The strict JSON envelope contains exactly `stages` (3–5 L12-K request + stdout-SHA256 bindings) and `refinement_stdout_sha256s` (2–4 lowercase SHA256 pins to the actual L12-L canonical output for consecutive pairs). Each adjacent pair is constructed from the literal same intermediate stage object; no independently substituted edge request is accepted. Obtain the stage and edge pins using the existing pinned K and L CLIs on canonical compact sorted JSON. The request digest covers canonical ASCII JSON, not whitespace in the original input. All exact-source pins are checked before any producer is run; checked buffers are staged privately for literal local CLI execution. This is source identity verification, not a hostile-runtime sandbox.

The output contains `summary_transport` and `mask_transport`, each the original L14 `transport` and `manifest` fields. To consume either, submit those fields with `operation:"decode"` to `python3 -I -B portable_lattice/l14/inert_table.py`. The consumer itself runs actual L14 encode **and** decode, requiring exact typed roundtrip. Both transport tables are anonymous aggregate counts: no row IDs, records, cell values, assignments, or external labels. No actual completion is output.

- Each zero-based edge has separate `all_admissible` and `original_conjunction_true` domains, and `before`, `retained`, `removed` summaries. Original-conjunction tallies are repeated for context and must not be summed across the two domains.
- Mask table: each edge/domain contains all 16 defined four-condition masks and one JSON-null mask for an undefined common denominator. Zero counts are explicit. Each row records exact before, retained and removed; loss-stage-so-far is the one-based destination stage ordinal at the first positive→zero transition, or null when none has been observed. Stage 0 is the initial stage. An initially unsupported condition is not mislabeled lost.
- The fixed four-condition order is inherited from L12-K: minimum common denominator; first adjacent difference range; second adjacent difference range; minimum all-three observed proportion. A full joint mask is 15. Scope is at most 64 declared roster rows and 8 unknown selected cells (6561 hypothetical completions, before equality restrictions). L12-L independently enumerates each completion space and rejects corrections, inferred propagation, incompatible targets/models, and stale pins. The consumer checks per-mask conservation, exact adjacent intermediate summary equality, original conjunction conservation, exact unknown-count reduction, and no resurrection. Undefined is neither false nor zero; an empty original TRUE domain is distinct from undefined common support in a nonempty domain.
- Explicit bound: 2–4 edges, at most 24 summary rows, 136 mask rows; maximum canonical request budget 5×(524288+4096)+4096 bytes; no truncation. Output ≤524288 bytes. The SHA256s identify supplied canonical bytes and actual producer outputs, not authorship or truth.

## Independent discriminator

One synthetic roster, same final evidence `UMO`. Resolving the last wave to O first and then the middle to M retains conjectural joint support until destination stage 2; resolving middle to M first loses it at stage 1. Both start with 27 completions and end with 3. Four fixed fixtures include both orders, undefined common support, and five stages. The direct tiny Cartesian oracle checks every mask for both edges independently of L; the fixed tests additionally check empty TRUE, failed stale/shape contracts, correction rejection, max-stage rows and all nine source-pin marker refusal controls.

    python3 -I -B portable_lattice/l12/refinement-support-transport/test_transport.py

All commands use the Python stdlib only and the exact source dependencies in SOURCE_PINS.json. No installation, registry, native route, external service, or deployment is implied.
