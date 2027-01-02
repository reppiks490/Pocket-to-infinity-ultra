# Pocket Lattice L19 — accessible coverage report

Offline original standard-library Python 3.10+ renderer. Consumes the exact
L03 grid-coverage receipt and L09 interval-conflict ledger receipt as data.
No call to source suppliers, clock assumptions, calendar access, network,
scripts from input, or filesystem writes. This differs from L13's data
dictionary: it renders point and duration coverage separately.

```sh
python3 -I -B coverage_report.py < example.json
python3 -B -m unittest -v test_coverage_report
sha256sum -c SHA256SUMS
```

One strict UTF-8 JSON request `{"grid": <L03 output>, "interval": <L09 output>}`;
8 MiB input, 12 MiB combined rendered UTF-8 HTML/text, 24 MiB serialized
receipt bound + final LF. Duplicate keys, noninteger numbers, malformed
or inconsistent ledger structure, and bounds failures refuse with fixed
stderr JSON, exit 2, empty stdout. API: `render(grid, interval)`.

From L03 the report independently calculates window/grid size, observed point
alignment, unique points and duplicate counts, off-grid and outside
classification, expected complement gap ranges and observation conservation.
The reconstruction must equal the supplied L03 receipt, including fraction,
classification and canonical ordering. A point is not an interval.

From L09 the report validates each supplied clipped-interval account,
count class and duration partition. It reconstructs exact clipped sweep
segments, active-ID witness prefix and omitted count, concurrency histogram,
peak, gap/union/double-coverage and multiplicity. Reconstruction must equal
the supplied L09 receipt. Original outside endpoints are not represented
in that receipt, so they cannot be independently reconstructed. Duration
units are caller-declared integers, not assumed UTC seconds. Double-covered
duration is time at multiplicity >= 2, not twice elapsed duration.

Both are explicitly observation-only and source completeness unverified.
No raw observations or input intervals were independently verified.
Empty windows report no expected points or no elapsed units; no percentages
are invented. HTML document contains four semantic tables with captions,
scoped row/column headers, language, title, headings and explicit status
text. User data is escaped text only; witness IDs are JSON-quoted so control
characters cannot break the tabular text. No active data-supplied links,
attributes, styles or scripts. Data sensitivity remains that of inputs.
UTF-8 exact output hashes include final LF. The CLI adds exact request
SHA-256. Tests include 23 malformed CLI inputs and semantic HTML parsing
with malicious witness ID. Example is the exact L03/L09 synthetic fixture
outputs embedded as data; no dependency on importing either module.
