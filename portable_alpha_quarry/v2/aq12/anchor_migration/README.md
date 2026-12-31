# AQ12-V2 Explicit Legacy Anchor Migration
Dependency-free Python 3 CLI: `python anchor_migration.py < example.json`.
The input contains old and new structured manuals (exact original compiler schema)
and a list of explicit {from,to} section ID pairs, not fragment strings.
A source must be a removed old ID; the target must be an old or new ID. Unique
sources and unique immediate destinations are required (strict one-to-one
edge policy); chained removed IDs may share the same final live destination.
Every declared chain must terminate at a current anchor: cycles, self loops,
dangling chains, duplicates, target collisions and preserved source overwrite
fail the entire request (exit 2, fixed JSON error stderr, no stdout).
A retained ID stays retained even with a changed title. Unmapped removed IDs
remain unresolved; equal titles do not establish identity. Report added, retained,
unresolved, actual old/new fragment sets, chain evidence and a flattened
`redirect_index` keyed by literal fragment. This is **inert local metadata** only:
it does not create active browser/HTTP redirects or HTML/script modifications.
An integration consumer must separately implement and verify any navigation.
All output anchors are generated through the exact audited compiler pin; it
cannot load arbitrary scripts or plugins. No external URLs, network, input HTML,
semantic text comparison, or inference of author intent. Synthetic fixture only.
Bounds: 524288 input bytes, 120 sections per manual, max 120 mapping edges,
original structured block/ID validation; at most 120^2 chain evidence entries.
Conservative restriction: separate removed IDs cannot target one shared immediate
destination even if a human intended that; multiple flattened targets can
arise only via a valid explicit chain. No cross-document or Unicode anchor support.
Run `python test_anchor.py` and `sha256sum -c SHA256SUMS`.
