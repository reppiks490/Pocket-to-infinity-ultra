# Pocket W82 corpus recovery
Fifteen fixed, local, text-only corpus operations. No network, provider, filesystem traversal, external content fetching, agents, credentials or command dispatch. This package is a self-contained standard-library Python and dependency-free JavaScript implementation. It handles caller-supplied documents only. Use anonymous educational/project-document fixtures; do not treat relevance scores as truth or authentication.

Run from this directory:
- `python verify.py` executes the 15 original positives and refusals through direct Python and the fixed CLI, generates 1,500 synthetic cross-runtime cases, and verifies original JS cases plus the 1,500 cases.
- `python cli.py corpus.term_statistics` accepts a bounded JSON object on stdin; see `retrieval-cases.json`.
- Import `computeCorpus` and `toolNames` from `corpus.mjs` in a supported JS runtime. Only the fifteen explicitly registered routes can execute.

The Galaxy candidate was independently built from saved v45 source 6e1d9982780ac88c93aca17b6ceb86de3b3b016e. The exact W82 pure corpus functions were added to the existing fixed local route registration with no new HTTP endpoint and no provider/access changes. 1,018 old route descriptors and 725 existing local executions were preserved; 15 new Worker positives, 30 Worker input/access refusals, 15 browser-bundle positives and refusals, and 1,500 exact reference cases in each built runtime passed. It reached 1,033 registered routes (740 local, 293 prior public reads). This is a tested candidate, not deployed or a new published version. The current 1,018-route saved v45 publication is independent and remains pending user approval.

Original W82 source identity is recorded in SOURCE_PROVENANCE.json; the JavaScript export wrapper and tiny Python compatibility definitions are additive. No VM-only production handoff: the complete portable package, fixtures and tests are here.
