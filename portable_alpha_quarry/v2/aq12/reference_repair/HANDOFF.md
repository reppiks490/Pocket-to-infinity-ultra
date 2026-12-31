AQ12-V2 fifth-cycle actual repair scope; claim issue #1 comment 8245719028.
Additive reference_repair/ only on existing normal PR #105. Parent
16830f19bdb1438f4416f713a5a0ea41e03f194d; inspected main
29d3c62e77c801692df01c6a90128938d8e7ed0e.
Pins read back unchanged from immutable prior parent:
- manual_pinned.py = portable_alpha_quarry/v2/aq12/manual.py
  SHA256 043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53
- migration_pinned.py = portable_alpha_quarry/v2/aq12/anchor_migration/anchor_migration.py
  SHA256 3b01046fd134a7321249cc0d5dec7248fd4e0728f460f306f5d2b3ddcb13a0dd
Seven actual CLI unittest methods passed; independent expected copy and direct
compiler CLI before/after input and output, 18 reference occurrence oracle,
opt-in/refusal/no-op/unused mapping, pin and byte/section/schema checks.
Actual example: three repairs, broken 5→2 (unmapped intentionally remain),
resolved 1→4. Original source immutable, data-only output. No active
redirects, user data, browser integration, registry, deployment or merge.
Next: independent integration lead review.
