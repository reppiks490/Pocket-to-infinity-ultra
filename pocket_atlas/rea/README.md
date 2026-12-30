# Repository analysis and execution evidence

This directory contains a pinned source audit of every record in the 150-project Repo Lab. Each repository keeps its exact recorded commit SHA in `dist/repo-catalog.json`; README snippets and build/test commands are documented as upstream notes, never as evidence that the upstream repository was run here.

- [agent-llm-web.md](agent-llm-web.md): 45 pinned projects in Agents & orchestration, LLM systems, and Web & app frameworks.
- [data-platforms.md](data-platforms.md): 45 pinned projects in Data engineering, Databases & search, and Observability.
- [cloud-dev-science.md](cloud-dev-science.md): 60 pinned projects in Cloud infrastructure, Developer tools, ML & scientific computing, and Robotics/security/systems.

The audits cite source entry points and data shapes, dependency manifests, licenses, build/test commands, and runtime requirements. They did not install or execute those 150 upstream repositories. The 150 site records therefore remain `setup_required`; capabilities in a library or a README launch command are not runnable adapters.

## Verified portable layer

The separately supplied Pocket source is v0.20.0/v23, source commit `8d064d5afcaebd62bd6d395255eb833e6377b2ba`, and declares 549 routes. The bundled registry binds 341 local computations and 208 public reads. Atlas runs local routes by exact name and refuses public reads by default; the MCP bridge enables only five no-key, fixed-origin metadata reads.

`execution/receipts/verification-summary.json` and its hash-linked ledger record 203 successful local route cases, 203 invalid input refusals, four multi-step workflows, and the MCP local invocation. One workflow performs a live public read that confirmed the pinned LangGraph commit `b792412387b682fae4e5468f39e197d6bafccd52`, then fingerprints the returned SHA locally. That API lookup verifies repository metadata only; it does not mean LangGraph source was built or executed. The separate 8-test suite passes, including an intent route recommendation and an unavailable task returning `NO_MATCH`.

The user described Pocket v24 with 604 routes, but the only supplied archive identifies itself as v23 with 549. Atlas does not claim the remaining 55 routes are present. The vendor archive's Site `project_id` was replaced with null; original and sanitized archive hashes are in `execution/SOURCE_PIN.json`. The supplied Pocket source includes no LICENSE or NOTICE file.
