# Alpha-Quarry AQ02 · local DOI syntax normalizer

Dependency-free Python 3.8+ function and CLI for converting common DOI reference forms to a consistent comparison name and percent-encoded HTTPS URL. No actual resolution, registry access, article retrieval or network operations. A result with supported=true means this utility recognizes its bounded syntax, not that the identifier exists, was assigned, resolves, or is associated with any specific article.

```sh
printf '%s\n' '"https://doi.org/10.1234/A%2FB"' | python3 -I -B normalize_doi.py
# {"supported":true,"doi":"10.1234/a/b","url":"https://doi.org/10.1234/a%2Fb","reason":"ok"}
python3 -I -B test_aq02.py -v
```

## Contract and explicit scope

Input: UTF-8 JSON string, or nonempty array of scalar values. Non-string entries within an array produce reason "type"; invalid top-level envelopes exit 2 with error "invalid_request". Maximum request body 1 MiB, maximum batch 1000; exceeding either exits 2 with error "input_limit". Identifier input and resulting URL are capped at 4096 characters; oversize rows return reason "length". All regular row results exit 0, including unsupported rows. Python callable normalize(value) returns the same row contract. Reason codes: ok, type, length, syntax, host, ambiguous, encoding, characters. Unsupported rows have null doi/url. No user identifiers are echoed unless successfully normalized.

Supported: raw DOI, visual doi: label (ASCII case-insensitive), exact doi.org or historical dx.doi.org host with HTTP(S), or schemeless host/path. Prefix must literally match 10. followed by decimal digit groups separated by dots, then a literal slash and nonempty suffix. No exact registrant range verification or universal DOI grammar; some valid identifiers are deliberately unsupported. Outer ASCII spaces and spaces after the visual label are trimmed. Suffix may contain printable Unicode but not whitespace, control/non-printable characters or backslash. ASCII case only is folded; Unicode case and composition are preserved. Punctuation is not heuristically stripped. Dot-segment suffix components (including percent-encoded ones) are refused to avoid URL interpretation differences.

Only HTTP/HTTPS and schemeless exact proxy host paths are percent-decoded, once, strictly as UTF-8; malformed escapes, invalid UTF-8, raw URL query/fragment delimiters including empty ones, non-proxy hosts, port/user-info, and percent-encoded/missing prefix delimiter are refused. Raw bare DOI syntax is literal: percent and question/hash symbols are retained then encoded in resulting URL. A doi: label containing percent, question or hash is refused because a visual label and encoded URI can be ambiguous. This utility does not interpret a generic doi: URI/URN or shortDOI. Use bare literal DOI or documented encoded URL form instead. URL path decoding never interprets '+' as space. In URLs raw characters must be RFC3986 path characters, so raw non-ASCII in URL is refused; encode it as UTF-8 first.

Normalized URLs retain selected standard safe punctuation; encode suffix slash, percent, question/hash, semicolon, non-ASCII, and other reserved bytes. Generated URL roundtrips under the same limits. The output URL is inert text; never opened by this tool. No claim that the proxy will resolve arbitrary synthetic IDs.

## Algorithm sources / scope decisions

- DOI Foundation official Handbook, §§3.2, 3.5, 3.8: https://www.doi.org/doi-handbook/DOI_Handbook_Final.pdf (prefix/suffix syntax, ASCII case folding, distinguish visual label from proxy URL, UTF-8 percent encoding by prefix/suffix).
- DOI Foundation, primary description: https://www.doi.org/the-identifier/what-is-a-doi/
- DOI Foundation resolution documentation: https://www.doi.org/the-identifier/resources/factsheets/doi-resolution-documentation
- Crossref display guidelines (historic HTTP/dx form, HTTPS preferred): https://www.crossref.org/display-guidelines/
- RFC 3986 URI syntax: https://www.rfc-editor.org/rfc/rfc3986

Original implementation and independent synthetic fixtures; no source copied from external packages, no downloaded metadata. Some literal examples may coincide with real names; no assignments verified or implied.
