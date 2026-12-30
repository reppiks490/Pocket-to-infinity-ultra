# Seven bounded offline text operations

First-party static text methods: exact paragraph and contiguous chunk offsets,
literal quotation verification (unique, ambiguous, missing, or supplied offset),
fixed lexical paragraph ranking, exact line-level diff, and literal Markdown
table parsing/rendering. All text is supplied by the caller; no internet fetching,
copyrighted external material, identity inference, execution or generated truth
claims. Offsets are zero-based Unicode codepoint indices, not UTF-8 bytes;
paragraph line numbers are one-based. Source hashes cover exact UTF-8 input.
Lexical relevance is not factual verification.

Markdown support is a bounded explicit-edge pipe-table subset with escaped
punctuation and alignment markers. Rendering escapes literal punctuation,
does not evaluate markup, and rejects ragged rows or multiline cells.
No arbitrary regular expressions or commands are accepted.

```sh
python -I -B portable_text/verify_text.py
python -I -B portable_text/verify_text.py --unified
python -I -B portable_text/verify_text_transport.py
```

The transport fixture uses all seven methods in one initialized local MCP,
turning synthetic evidence into an exact-offset Markdown table and an actual
editable Word table independently read back. No user data, provider calls or
host permission changes.
