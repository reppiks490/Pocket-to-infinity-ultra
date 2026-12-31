# HANDOFF — AQ12 V3-A

Claim #1 8253195627 (accepted), main 2e89624e4866a340f5280d220dfc602ffef7d58e, existing #105 parent d8f2a7efdb018fd22e939f48a075817a200681e3, branch model/alpha-quarry/aq12-v2-20261231. Additive paths only under portable_alpha_quarry/v2/aq12/v3/.

Exact reviewed own V2 sources (copied from #105 parent reference_repair/):
- manual_pinned.py blob 6b8752f665d085941ea270bc2adb8cceaaa7dff5 SHA 043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53.
- migration_pinned.py blob b59f8d9debd92419e8f38bfa74091ec357c391fe SHA 3b01046fd134a7321249cc0d5dec7248fd4e0728f460f306f5d2b3ddcb13a0dd.
- reference_repair.py blob 770ef333caad16ce6284d60e3891890560c8098b SHA 8dd2f6540e9d5288fe5dc7f77413f578df6d9fced3a4a290cade88eb0a29fdac.
These are fixed-pin reviewed data-only entrypoints; no other team or arbitrary code execution.

Exact fixture receipts from newly delivered V3 producer PRs path portable_alpha_quarry/v2/aqNN/v3/example-output.json:
- aq04-example.json #106 b425042e931c968d49aea9682ef9b90fe5490b5d blob 09d64a2ccce455c359d7cd6496a3a8ba20cef378 SHA de463bdfe189998b311a1da646b5ff8321791aebb7c01b0c9b5444e65853791c.
- aq08-example.json #116 269f98f5df85e0572abfdf2dc22c5477941b75ef blob 4c8d74b1e3eb30b2cb1d7f7bb80b60c4956495a2 SHA 367e540f1f72fd165257c316398adb6f42b463637bf57e1ee1bae6da4e8f4254.
- aq01-example.json #119 bb022d24b3bb1eccf4b39a7ec82547446bf6cc64 blob 92b0e21e6f3c6d7d4c7de1dd166375208c1fa439 SHA 3106e0693b190be66f208603bcbb560334fd2d26980bf58830d4cee9799bed0f.

15 actual new test methods / 21 CLI invocations per suite including refusal/negative controls; independent exact arithmetic expectations, source index/digest checks, static HTML link oracle and before/after count conservation. Red-green tests checked missing implementation and rehashed internal record/temporal/dimensional inconsistencies, all final methods pass Python 3.12.16. Fixed input/output pairs separately generated for both repair and no repair. AQ11 not integrated into this fixed first milestone (candidate not required); this is a three-producer composition with no source/authenticity inference. Full repository suite deliberately not executed; shared integration lead chooses review/merge, no registry/deploy. Independent AQ20 may reuse the exact fixture and receipt in a fixed composition after checking pins.
