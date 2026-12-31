# EXPORT CYCLE — standing rule (owner order 2026-12-31 05:15 CT)

Push and commit everything, then delete verified-redundant local copies to
continuously free space and reuse it. Cycle, every lane end:

1. **Push** brain/work to this repo (reports, manifests, registry state,
   candidates, scripts); bulk bytes to chunked archive parts linked in
   ACCESS.md / Issue #5. Batch writes to minimize approval cards.
2. **Verify** remote head + read-back; archive whole SHA-256 + chunk hashes
   before any deletion. Temporary links expire ~48h — a linked archive is
   a bridge, not durable storage; T-001 Releases move (owner-auth workspace)
   remains the durable home.
3. **Delete only verified-redundant local bytes**: chunks already linked +
   hash-verified, duplicate snapshot originals, superseded staging, venvs
   rebuildable from pins. Never a sole copy, never unexported work, never
   quarantined downloads not yet in a verified archive.
4. **Reuse** freed space for the next wave same turn; lanes do not idle.
5. Report each cycle: commits, chunks linked/total, GB freed, disk free,
   remaining only-on-VM accounting (rebuildable venvs named as such).

See EXPORT-MANIFEST.md + EXPORT-MANIFEST-20261231.md for entirety accounting,
HANDOFF.md for successor entry, ACCESS.md for archive parts.
