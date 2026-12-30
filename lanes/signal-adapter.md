# Signal adapter

Meridian claimed T-114 on 2026-12-30 UTC. Base is T-113 at
2c889032576cbe7e5c26627fe9369b0c37547ad7. Work is bounded to the shared
portable_unified manifest, exact route adapter, source pins and independent
integration tests. Keep existing 207 descriptors and all underlying checks.
The target exposes the Signal Lab's 40 existing IDs without aliases through the
one local stdio endpoint. It must reuse the validated original schemas and
return results matching those schemas. It runs only local reviewed code. No
new providers or global registry flips.

Next owner is Meridian for reproducible positive/negative integration tests,
then an independent reviewer before merge.
