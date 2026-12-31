# E01: Offline evidence pipeline

From the source ZIP root (Python 3.9+, standard library only):

```sh
python -m portable_lattice.evidence_pipeline.pipeline < portable_lattice/evidence_pipeline/example.json
python -m unittest discover -s portable_lattice/evidence_pipeline -v
```

Give one UTF-8 JSON request, at most 2 MiB, containing exactly:
- `before_jsonl`, `after_jsonl`: UTF-8 strings with LF-delimited flat JSON objects.
- `key_fields`: 1 to 8 unique field names, in comparison order; every compared row must have a non-null scalar for each name.
- `revisions`: flat-payload L04 records containing `entity_id`, `revision_id`, `effective_at`, `recorded_at`, and `payload`. Payloads must carry the business key fields. Entity IDs select revision winners; they are not injected as payload keys.
- `effective_at`, `known_at`: inclusive UTC timestamps in YYYY-MM-DDTHH:MM:SSZ format.

L16 quarantines malformed snapshot lines, with exact UTF-8 line SHA-256 (including original LF or CRLF when present). L01 and L02 then operate on accepted rows only. Invalid envelope, invalid revision stream, or records outside the downstream scalar/key/size contract fail closed (exit 2, fixed error on stderr, empty stdout). A transport string cannot represent arbitrary invalid UTF-8 bytes. Duplicate keys in the envelope or revisions fail closed; duplicate keys in a snapshot line are quarantined.

The observed section compares accepted before with accepted after. The historical section selects only revisions on or before both cutoffs and compares their projected payloads to accepted after as a **separate** diagnostic, not a point-in-time claim about the later snapshot. Excluded recorded/effective/both buckets are mutually exclusive; superseded rows were eligible but did not win. Comparison outputs contain data values and should inherit the inputs' handling restrictions.

The envelope and quarantine input hashes identify exact transport bytes. Other stage input/result hashes cover ASCII JSON with sorted keys, no optional whitespace, escaped non-ASCII and no trailing LF (Python JSON scalar spelling). Each result hashes its emitted stage result, not the whole report. CLI output itself ends with LF. Conservation checks account for every classified source line, revision and compared row; `partial_source_rows` is never presented as full completeness. Even a clean sample is only evidence for supplied rows. There is no network, filesystem write, provider, dynamic dispatch, or input-controlled code evaluation in the pipeline.

The example includes two malformed lines, a newly observed field, duplicate integer key residuals distinct from a string key, and a later-recorded correction excluded even though its effective time is eligible. The vendored imports in the source ZIP are exact reviewed sibling bytes, recorded in `MANIFEST.json`; an integrated working tree should supply those sibling modules directly.
