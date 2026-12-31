# L12-D portable explicit panel-wave attrition audit

Claim #1 comment 8249550844; exact #139 head 6f63bd9f9b60fc970e0450b16f635be1eac1bd26. Exact root attrition.py Git blob 293130072bd9e0c9f5b5d7aa350657fd004d8f83 SHA256 036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427 independently matched, source read in full before execution. Distinct from balanced-intersection port: exact base observation accounting over explicitly supplied wave order and union of reported IDs.

Pure ES module audit(spec), parseRequest(text); fixed Node stdin CLI. Four distinct states eligible_observed, eligible_missing, ineligible, unknown (no reported observation or eligibility for that ID/wave). Ordered wave summaries, explicit eligible denominator and unreduced observed fraction (0/0 is no denominator, not a population rate), baseline enrolled, later first entrants, returned with every intervening gap state, observation exits with exact next state, complete adjacent 4x4 transition matrices. IDs code-point sorted. No permanent dropout, unknown=missing inference, external cohort or underlying population claim. First observed later is a later entrant by supplied record history, not first real world observation.

Bounded 2 MiB raw request, <=64 explicit unique waves, <=16000 unique ID-wave records, <=1000 distinct union IDs, labels nonblank <=128 UTF-8 bytes, exact booleans, disallow observed ineligible, no numeric JSON values at any level, no duplicate keys, valid UTF-8. Parser's explicit 512-depth guard may differ from Python runtime recursion boundary for deeply nested malformed input; valid schema is shallow. Pure API expects parsed JSON-compatible objects. Node/Python full canonical semantic output and error code equality for tested cases, not raw stdout formatting or universal malformed parser precedence.

From ZIP root:
- node --test portable_lattice/l12/js-attrition/test.mjs
- node portable_lattice/l12/js-attrition/cli.mjs < portable_lattice/l12/js-attrition/example.json | cmp - portable_lattice/l12/js-attrition/example.expected.json
- python -B portable_lattice/l12/js-attrition/parity.py | cmp - portable_lattice/l12/js-attrition/receipt.json

186 paired actual Python/Node cases: 160 positive full report equality, 26 refusal full error equality, 160 independent full row-history oracles/659 4x4 transition matrices, 30 permutation controls. 4 Node unit tests; max rows/IDs/waves/label bytes/raw input and refusal boundaries, Unicode, empty denominators and mixed gap states. All synthetic. No GitHub writes, external sources, installs, browser/device or deployment claims.
