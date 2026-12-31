# Alpha-Quarry AQ01 · scholarly identifier checksum utility

A dependency-free Python 3.8+ CLI and function for local syntax/checksum screening of ISBN-10, ISBN-13, ISSN and ORCID identifiers. No lookup, external service, database, registry or network required.

## Run

```sh
printf '%s\n' '{"kind":"issn","value":"00000019"}' | python3 -I -B identifiers.py
# {"valid":true,"canonical":"0000-0019","reason":"ok"}
python3 -I -B test_aq01.py -v
```

Input is one JSON object with exactly `kind` and `value`, or a nonempty array of such objects. Supported kind names: `isbn10`, `isbn13`, `issn`, `orcid`. Identifier values must be strings to preserve zeroes. A JSON array returns a same-length ordered result array; no implicit identifier type guessing. The callable `validate(kind, value)` has the same row contract. Valid results mean supported syntax, prefix checks where applicable and check-digit match only, never existence, issuer assignment, identity, publication or ownership. For invalid results canonical is null; reason codes are `kind`, `type`, `length`, `format`, `prefix`, `checksum`. Valid reason is `ok`. Malformed or ambiguous JSON/envelope exits 2 with `invalid_request`, body >1 MiB or >1000 rows exits 2 with `input_limit`; ordinary invalid identifier rows still exit 0. String length cap 128 characters. Duplicate JSON keys/nonfinite constants are refused. Only ASCII digits/separators recognized; surrounding ASCII spaces trimmed.

- ISBN accepts compact or singly space/hyphen-separated digits, including hyphen before terminal X. Canonical form compact uppercase. Does not check dynamic registrant range allocations or group separator accuracy; rejects non-978/979 ISBN-13 prefix and 9790 (reserved ISMN).
- ISSN accepts exactly eight compact symbols or four-four ASCII hyphen grouping; canonical four-four uppercase.
- ORCID accepts compact or properly grouped ID, or exact lowercase HTTPS orcid.org URL with grouped ID. Canonical HTTPS grouped uppercase. Query, fragments, ports, credentials, other hosts, and encoded paths are refused. A terminal lowercase x is intentionally normalized in all applicable schemes, not asserted to be a strict canonical representation of the input itself.
- Check digit can be X for ISBN-10, ISSN and ORCID. ISBN-13 must end in a decimal digit.

### Algorithm reference (not copied code)

- International ISBN Agency: https://www.isbn-international.org/content/what-isbn/10 (ISBN-13 alternates weights 1 and 3 modulo 10).
- Library and Archives Canada historical ISBN guidance: https://publications.gc.ca/collections/collection_2024/bac-lac/SN3-207-1984-eng.pdf (ISBN-10 weights 10 to 2, modulus 11).
- International ISSN Centre, ISSN Manual, May 2025: https://www.issn.org/wp-content/uploads/2025/05/Manual-ISSN_ENG-marc21_May2025.pdf (ISSN weights 8 to 2, modulus 11).
- ORCID: https://support.orcid.org/hc/en-us/articles/360006897674-Structure-of-the-ORCID-Identifier (ISO 7064 MOD 11-2; output full HTTPS URI).
- International ISMN Agency: https://ismn-international.org/ismn/the-ismn/ (979-0 reserved).

All fixture strings are synthetic checksum examples, not looked-up records or actual identity claims. No article/record content collected. Original source for owner integration; no third-party source or dependencies.
