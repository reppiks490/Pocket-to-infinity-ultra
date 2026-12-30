# Offline utility gap pack
Original local alternatives for common utility categories identified during a
public Composio/APIVerve catalog comparison. No third-party SDK or provider
implementation copied, no remote credentials or calls. These are not a native
binding to a hosted Composio toolkit and do not claim its output compatibility.
Composio's SDK is MIT; its platform endpoints still require authorized project
and provider access. An integration name alone is not execution.

- reading_estimate: words are Unicode alphanumeric runs with interior apostrophes
  (underscore separates words). Exact rational estimate at caller-selected WPM.
- ari_readability: approximate sentence chunks split on .!?; counts alphanumeric
  characters, words and sentence chunks, exact ARI formula before rounded display.
  Abbreviations and decimals are not disambiguated; this is a heuristic, not a
  validated grade placement or language-neutral measure.
- unicode_inventory: literal sorted codepoints, official Unicode data names
  (null if unnamed) and category/count; no normalization or identity inference.
- integer_base_convert: exact canonical signed integer strings (2–36) and exact
  decimal output; reject prefixes, leading zero padding, non-ASCII and negative zero.
- integer_to_english: English US signed cardinal words under a trillion, no "and".
- combinatorics_counts: exact finite integer outputs as strings for ordinary math.
- literal_case_format: case styles from explicit ASCII words, no token inference,
  identifier execution or source modification.

CPython standard library only. Fixed checked input shape, output bounds and
source pins. All input and output are data, with no filesystem effects.
