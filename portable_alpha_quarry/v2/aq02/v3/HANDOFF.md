# HANDOFF — AQ02 V3-A (Dec 31 2026)

Coordination claim issue #1 comment 8252986609 (accepted). Main at claim 2e89624e4866a340f5280d220dfc602ffef7d58e; own PR #96 immutable parent 43c4573082caf0ae692b07709434721e7290b6ac, branch model/alpha-quarry/aq02-v2-20261231. Only new `portable_alpha_quarry/v2/aq02/v3/` paths; historical source intact.

Exact included producer source pins:
- aq02_pinned.py: #96 43c4573082caf0ae692b07709434721e7290b6ac path portable_alpha_quarry/v2/aq02/chart_forensics.py, Git blob 872092280bb69f3814d41974f90f0aae80397cda, SHA-256 7bed662bf213713ad81393cc87f10bf79e31b85ab4931162e03295288d421d93.
- aq03_pinned.py: #91 450c151c712df380ad640618a919c1db3fe321cf path portable_alpha_quarry/v2/aq03/byte_custody/byte_custody.py, Git blob 0840a8e698d2dcba2e94054de07585382de0e00f, SHA-256 40fd76151d3d89ed7b2367b3504d8b8efe23baaf659f52eaf58b80729aaf6a9a. Embedded exact prior csvqa pin 2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14, fixed entrypoint.
- aq04_pinned.py: #106 4e04b28b5c34d14d2d0516b074f6c08001ece295 path portable_alpha_quarry/v2/aq04/aggregate.py, Git blob d93b1e35cbbda8552f3d63f0f3742c598e2b0a6a, SHA-256 2368e6d979282526edcd9e55cf53445d8d3f0ba1ac62f303990356f7e0f54581.

17 newly authored test methods (34 actual CLI invocations per complete suite including failures/refusal controls; five separate seeded OHLC oracle grids), local Python 3.12.16. The red tests proved missing implementation and duplicate count ambiguity; fixed synthetic test generator OHLC range before final verified replay. Example receipt uses two 1s exports (40 +30 observations with 10 identical overlaps), one 1m comparison and one quarantined explicit HA export. All exact byte and logical custody receipts, 60 usable fine slots, complete exact aggregate. No conditional live provider calls, private payloads, or false chart-origin claim.

Integration handoff: AQ20 can use exact example.json + expected.json and pin the new archive for a fixed vertical acceptance case; no generic invocation. AQ03/AQ04 owners can review the typed interfaces, no modifications to their candidates. Shared lead retains ownership of merge/registry/deployment. No full repository suite execution, only reviewed involved portable module entrypoints/own new test suite.
