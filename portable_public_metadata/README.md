# Public educational metadata connector
Separate fixed read-only MCP/CLI; the 226 offline local tools and 1,000 hosted
registry routes remain unchanged. Four new network-dependent operations for
an authorized host with normal outbound HTTPS already available. These are
not authenticated Composio toolkit executions nor a claim of host activation.

* Historical prize category/year metadata: official Nobel Prize API v2.1, six
  categories max, 1901–2026. Retains exact category/year/date; derived laureate
  count is null for absent list, zero for empty list. No identities or citations.
* Museum departments: public Met Collection API directory only.
* Museum known object: basic identifying metadata, exact ID, no artwork image
  or image URL, artist biography, or narrative. Preserve public-domain flag
  exactly; that field alone does not grant a license.
* Museum title IDs: current v1.1 search API, 1–10 first-page IDs; retain total
  and explicit truncation, never fetch next pages automatically. The v1 search
  retired October 2026 and is not used.

Provider docs and terms:
- https://www.nobelprize.org/about/terms-of-use-for-api-nobelprize-org-and-data-nobelprize-org/
- https://metmuseum.github.io/
- https://www.metmuseum.org/hubs/open-access

Selected metadata is made available under CC0, subject to provider terms.
Cite the provider and exact source URL, no endorsement, no other content
licensing implied. Each call performs at most one fixed HTTPS GET, explicit
validated arguments, bounded response; redirects denied, no generic URL tool,
no retries. Current session stops using provider on authorization or
rate-limit refusal. MCP calls spaced at least 1.1 seconds; callers must not
parallelize or defeat provider limits, and should cache suitable results
outside the connector if needed. CLI users likewise pace calls. No API key,
external install, write action or paid service.

    python -I -B portable_public_metadata/native_public_metadata.py list
    python -I -B portable_public_metadata/native_public_metadata.py mcp
    python -I -B portable_public_metadata/verify_metadata.py

Run separate opt-in `verify_live.py` only if authorized network is available.
Five small provider reads, then stops; no retry or credential prompts.
Offline checks alone never prove live connection.
