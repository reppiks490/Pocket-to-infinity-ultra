# L13-B — accessible dictionary comparison

Original offline Python 3.10+ standard-library static report comparing
two supplied dictionary snapshots. Each is independently validated through
the exact original reviewed L13 renderer. This is distinct from raw-record
schema-drift inference or temporal coverage reporting.

From source ZIP root:
```sh
python3 -B -m portable_lattice.l13.delta.dictionary_delta < portable_lattice/l13/delta/example.json
python3 -B -m unittest discover -s portable_lattice/l13/delta -v
```

One strict UTF-8 JSON envelope up to 512 KiB exactly contains before and
after, each with L13 fields and column_counts. Names are unique literal
field IDs (no normalization/case folding); L13 validates 1–128 fields per
side, metadata, control-free text, boolean requiredness, count limits,
one common denominator per snapshot and exact count conservation.
Every supplied count is nonnegative integer, not boolean. Missing/extra
fields, mismatched IDs, duplicate JSON keys, malformed rows and bounds
violations fail closed with fixed JSON stderr exit 2, empty stdout.
API: render(before,after).

Fields are sorted and distinctly classified introduced, removed or common.
Common fields compare exact type, unit, description and required
declarations, independent of observations. A missing unit declaration is
distinguished from declared empty string; no invented metadata on absent
fields. Declared-required is not observed-required. Observed availability
has independent absent, explicit-null and non-null count/denominator
fractions; exact reduced Fraction ratios and exact direction.
An unavailable field has no counts or denominator; a declared field in
an empty snapshot reports count 0, denominator 0 and unavailable rate.
Neither is treated as a zero rate; comparison direction is unavailable.
Equal ratios despite differing denominators report unchanged.

Machine-readable receipt retains before/after declarations and observation
states; HTML and plain text render matching two semantic tables with
caption, headings, scoped row/column headers and explicit text status.
All data enters HTML as escaped text only; no inline scripts, event handlers,
links, CSS or remote content. Original L13 refuses controls, so user data
cannot break tabular plain text cells. HTML/text SHA-256 are exact UTF-8
bytes including terminal LF, CLI request SHA covers exact input bytes,
and before/after renderer hashes cover compact ASCII JSON sorted keys of
the original L13 output. Original renderer hashes preserve input order;
the comparison fields and rendered report are sorted by literal names.
Output bound 8 MiB combined HTML/text and 16 MiB serialized receipt + LF.
Labels may contain sensitive text; apply original input handling rules.

Six tests include 100 exact randomized Fraction oracle cases, 22 invalid
CLI inputs, both schema/domain separation and independent HTMLParser text/
markup/escaping checks. No browser or visual validation claim, inferred
type validity, schema migration authorization, source completeness,
replacement of old L13, network, providers or external dependencies.
