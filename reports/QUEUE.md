# ULTRA queue readiness

Run `python3 -B pocket.py queue` at the repository root. Run the independent
checks with `python3 -I -B -S tests/test_queue.py -v`. Both use the Python
standard library. The `snapshot` field reads four project reports and checks free space on the filesystem containing the project root. The outer report also checks the local body if available. Select a verified copy with `queue --body DIR`. The following fields and scope refer to `snapshot`.

## Reading the output

`ok` indicates that all four reports matched the pinned bytes and the
cross-checks passed. No output authorizes a download, installation, registry
change, provider call, key capture, order or live trade. All inventory figures
refer to the reports dated 2026-12-29. There is no probe of a live catalog,
quarantined files, connected accounts, current free tiers or installed packages.

* **Phase 1.** The snapshot ranks 255 artifacts covering 3,225 registry records.
  U1 reported 25 successful packages spanning 26 artifacts and 103 records.
  Do not subtract packages from the artifact count. This checkout does not
  establish the exact remaining live inventory. Proprietary items require
  owner review, copyleft items stay study-only, unknown licenses stay blocked
  and hostile tools must never be activated.
* **Phase 2.** The four priorities are FMP (28), FactorWeave (14),
  Massive / Polygon (4) and Firecrawl (41 remaining). The 87 possible tools
  require owner-managed setup through approved credential handling, current
  entitlement checks and provider verification. Zero are verified by this
  command. The earlier 13 reported keyless tools are separate. Stop on HTTP 429.
* **Phase 3.** The 50 rows retain report rank order. A second table in the
  same report identifies the 20 quarantined downloads and their historical
  revision prefixes and static flag counts. Flags indicate review workload.
  Of the other 30, four have permissive labels requiring verification,
  25 have no established license and one is copyleft. No license grant has
  been independently checked here.
* **U2.** All 20 require fresh explicit batch approval. The five frontier
  entries already appear among the 20 reported downloads. The other 15
  are Phase 1 package candidates representing 106 reported records.
  Several index lists are truncated, so only their first index is given.
  The unclassified autogen license needs review. Keep flagged code in
  quarantine pending review, use isolated offline checks with synthetic
  inputs and scrubbed environments after approval, and require a separate
  owner decision for unclear weight licenses or weights above 10 GB.

## Local guard and evidence updates

At or below 40 GiB free, or if disk state is unavailable, storage work must
stop for review. Free space is the only live measurement. A single reading
cannot determine cumulative growth, which stays null. Review before adding
50 GB cumulatively regardless of free space.

`sources_sha256` maps the four project paths to exact hashes. Missing,
changed (including line endings), linked, oversized, malformed or
contradictory sources suppress all candidate output. To review a new
snapshot, inspect the changes independently, reconcile the two frontier
tables and the U2 overlap, review license gates and counts, update the
pins and tests together, and rerun the checks. Hashes bind the report
versions to this source revision and do not authenticate outside publishers.
