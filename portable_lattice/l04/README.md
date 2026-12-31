# Pocket Lattice L04 · Bitemporal historical cutoff

Offline point-in-time data selection for independent effective-time and knowledge-time cutoffs. A correction recorded on March 1 cannot enter a February knowledge snapshot, even if that correction is effective in January. A row recorded early but effective in the future is also excluded. Nothing connects to a provider, registry, network, execution service, or repository writer.

## Run

Requires Python 3.9+ and its standard library.

```sh
python3 bitemporal.py < example.json
python3 -m unittest -v
sha256sum -c SHA256SUMS
```

The CLI accepts UTF-8 JSON on stdin only: exactly `{"revisions":[…],"effective_at":"…Z","known_at":"…Z"}`. Success writes one deterministic JSON object plus newline to stdout; invalid input exits 2, emits a fixed JSON error on stderr, and writes no partial result. Hash the exact source when composing downstream.

Input records require exactly `entity_id`, `effective_at`, `recorded_at`, `revision_id`, and `payload`. IDs are nonblank strings preserved literally, revision IDs globally unique. Time fields are zero-padded UTC RFC3339 second precision using uppercase T/Z, Gregorian calendar years 0001–9999 and seconds 00–59 (no leap-second representation). Payload is a flat JSON object of nulls, booleans, finite floats, interoperable integers within ±(2⁵³−1), and strings. No nested values, unpaired surrogates, or duplicate JSON keys. Limits: 4 MiB CLI input, 10,000 rows, 64 fields per payload, 256 Unicode code points per ID/key, 4,096 per scalar string.

## API and result

`from bitemporal import retrieve` then `retrieve(revisions, effective_at, known_at)`.

1. Validate all records and reject any duplicate revision ID or any duplicate `(entity_id,effective_at,recorded_at)`, including identical payloads and out-of-cutoff rows. Invalid requests raise `ValueError`. No silent, lexical, or input-order tie-break.
2. Include only records where both timestamps are at or before the respective cutoff. For each entity, choose the maximum `(effective_at,recorded_at)` among eligible rows. This is last-effective, then last-recorded, not last-recorded overall.
3. Return an object with both cutoff strings, the list `selected` of complete copied records (including both timestamps, IDs and payload, sorted lexically by entity ID), and `counts`.

`counts` gives `input`, `selected`, `rejected`, `excluded`, `excluded_effective`, `excluded_recorded`, `excluded_both` and `superseded`. The three excluded subcounts are disjoint; superseded rows met both cutoffs but lost to another eligible row. Successful reports have zero rejected: invalid input fails as a whole, not via row dropping. Counts cover the entire supplied batch and deliberately disclose its excluded-row volume; **only selected records** are suitable as historical model inputs. The audit does not assert provider provenance, completeness, or truth of supplied timestamps. It does not model deletions, intervals, correction identities beyond the explicit effective timestamp, or data available outside input.

For the synthetic example the selected revisions are A2 and C1. A3 was not known at the cutoff and B1 was not yet effective. A1 was eligible but superseded.

Source base assessed: `08d67290dc94f24588be48dc78b81c23e1026618`; mission L04, coordination claim 8243325298. No GitHub changes are represented by this payload. 
