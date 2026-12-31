# AQ20 V3-A · Additive verified source release and fixed vertical acceptance

This is a *new additive layer*, not a replacement for revision4. Includes exactly the 19 original V3 source ZIPs from AQ01–AQ19, pinned by exact Git commit/path, SHA-256, byte count and member count. Prior revision4 remains immutable at commit fee3187ab5eb21a3d0537c849e04806dd4a94f92, containing 60 source archives and 616 physically verified logical paths. All previous original and acceptance layers are preserved through the exact source capsule reference; acceptance4, acceptance6, and independent physical revision4 proof are separately pinned in SOURCE-PINS.json. The latter proof is also embedded unchanged to independently compare the old 616-path index against the new paths. Current remote prior archive bytes freshly SHA-256-checked, not re-extracted from revision4 after host reconnect. No old test credit repeated.

Unpack this source release ZIP, then on Python 3.12+:

```
python -B verify_release.py
python -B test_release.py
python -B vertical_acceptance.py
python -B test_vertical.py
sha256sum -c SHA256SUMS
```

SOURCE-CUSTODY.json records each physical path/hash/size. The static checker checks all 19 exact ZIPs, their CRC, inner SHA256SUMS and per-member manifest coverage, refuses collision/prefix/casefold/unsafe paths, physically restores bytes into a new temporary directory, and compares the old immutable proof index with new paths. No archive code is executed by custody checker. 19 new source archives + 209 inner members = 228 new logical paths. Prior 60 source archives/616 paths + new19/228 = 79 source archives/844 distinct paths across exact referenced layers. Counts exclude acceptance, verifier, and historical proof files.

VERTICAL-ACCEPTANCE.json is a new actual, fixed independent integration observation. It uses three explicitly reviewed original V3 programs and the exact AQ01 intake bridge dependencies, never arbitrary invocation. Two selected DataCite synthetic receipt editions (metadata versions 3 and 5), their exact canonical receipt hashes and independent normalized-record hashes, actual AQ01 intake/revision and actual AQ12 evidence-manual repair. Early observed_at exactly second, later fractional timestamp intentionally unavailable in old dossier; rights unknown. Explicit unchanged claim statement with modified DOI record identity and introduced missing local reference, exact revision receipt digest and manual reference digest match. Renamed evidence is broken unless caller explicitly authorizes relocation to the same exact receipt bytes. Four negative controls: altered DOI refused, duplicated receipts ambiguous (no auto-merge), wrong expected digest remains broken even with explicit mapping, tampered bytes invalid. 11 actual producer CLI invocations per fixed acceptance and one new test method reporting independent result; 3 additional static custody test methods. Examples and tests are synthetic. The 19 prior producer suites were already independently replayed in each reviewed candidate; this release does NOT rerun arbitrary archived code, recount historical tests, claim all-producer runtime/native/CI, actual source authenticity, market recovery, browser, registry, integration, or live deployment.

All new source/receipt bytes are immutable original candidates; integration lead decides merges and live registry. For exact prior references, use commit/path from SOURCE-PINS.json and confirm listed SHA before use. Prior physical proof is historical, while new static physical restore and fixed vertical run are fresh.
