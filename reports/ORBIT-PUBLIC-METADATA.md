# Optional public cultural metadata MCP

## Four actual provider calls

The current main branch adds an independent, standard-library-only MCP for
four fixed public metadata reads:

| Tool | Provider | Input | Bounded result |
|---|---|---|---|
| `culture.prize_year_metadata` | Nobel Prize API v2.1 | Year 1901–2026 | Six category/year/date records and derived laureate counts; excludes identities and motivations |
| `culture.met_departments` | The Met Collection API | No arguments | Department IDs and display names |
| `culture.met_object_metadata` | The Met Collection API | One known object ID | Basic object fields; no image, image URL, artist identity, or narrative |
| `culture.met_title_ids` | The Met Collection API v1.1 | Literal title query and limit 1–10 | First-page matching IDs, result count, and truncation flag |

Each call is one fixed HTTPS GET. The connector validates arguments, caps
responses at 256 KiB, refuses redirects, makes no retries, spaces calls by at
least 1.1 seconds and holds a provider after refusal/rate limit during that
session. There is no generic URL tool, key, account action, install or write
operation. It returns the exact source URL, provider attribution, retrieval
time and response hash. The Met public-domain flag is reported as provider
metadata and does not license an image. The connector retrieves no images.

This is a separate network MCP, not an addition to `pilot serve`, the 226
offline worker count, the 264-ID Orbit catalog, or the W08 local route
arithmetic. A host must separately allow outbound HTTPS and the caller must
choose one of these tools. If unavailable or rate-limited, the connector
returns a refusal and stops that provider for the session.

## Use and verify

```sh
python3 -IB portable_public_metadata/native_public_metadata.py list
python3 -IB portable_public_metadata/native_public_metadata.py mcp
python3 -IB portable_public_metadata/verify_metadata.py
python3 -IB portable_public_metadata/verify_workbook.py
```

The last two commands are offline checks and do not contact providers. The
optional live verifier performs five paced public reads (one CLI call and
four MCP calls), then exits. It uses no credentials and does not retry:

```sh
python3 -IB portable_public_metadata/verify_live.py
```

The upstream `FRESH_VERIFICATION.json` records five successful 200 responses,
route arguments, source URLs, retrieval timestamps and response hashes. This
handoff also includes an independently replayed live receipt at
[`public-metadata-live.json`](receipts/public-metadata-live.json). The result
is live metadata, so the provider can change it after these checks.

The selected metadata is marked CC0-1.0 subject to provider terms. Cite the
specific source and terms; do not imply endorsement or extend the metadata
license to other provider content. The adapter source provenance and complete
terms links are in `portable_public_metadata/`.
