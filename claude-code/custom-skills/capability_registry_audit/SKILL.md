# Capability Registry Audit

## Separate the counts before reporting any of them

- Report records, invocable records, unique capabilities, and receipt classes as separate numbers every time. A catalog record is an entry, an invocable record has a wired entrypoint, and a unique capability has its own evidence, so never sell one count as another.

- Reconcile the headline total from its parts before publishing it. Show each status bucket, check that the buckets sum to the total, and name any overlap between buckets instead of double counting it.

- Deduplicate by evidence, not only by identifier or name. Group records that share one package, entrypoint, or smoke test, and count that group as one verified capability until each record has separate execution evidence.

- Keep quarantined, metadata-only, key-blocked, and connect-blocked records in the report beside the invocable count. Growth in records with no growth in verified capability is catalog growth, and saying so plainly is part of the result.

## Classify every receipt honestly

- Label each receipt by what it actually proved. Use real-task result, import, help, startup, construction, bound-route catalog, host-connector match, and public-API classes, and never upgrade a weaker class in the headline.

- Mark a missing receipt as missing. Do not fabricate, borrow, or imply a receipt from a sibling record in the same package.

- Record the limits beside each capability. Note whether it needs an authorized host, credentials, paid access, network, model weights, or an unavailable dependency, and keep unknown, restricted, or unsafe items quarantined.

- Flip a record to invocable only on exact evidence for that record. When a connected service exposes a subset of its catalog tools, flip the exact tool matches and leave the non-exposed remainder blocked, never flipping by service name.

- Activate downloaded code only in the approved isolated pattern. Use pinned installs, a scrubbed environment, and offline synthetic smokes, keep license and study-only flags attached to the record, and stop for the user's explicit call on a new execution-risk batch or a source-distribution exception.

- Downgrade local runnability when you delete the environment an entrypoint runs from. Deleting rebuildable activated environments to free space leaves those records needing a rebuild and a fresh smoke before they run locally again, so record that state beside the count instead of reporting the invocable headline unchanged and unqualified.

## Publish an auditable export

- Export the complete sanitized registry in a machine-readable form with unique identifiers, names, versions, source references, categories, and current status. Keep credentials, private addresses, proprietary material, and unreviewed binaries out of the export.

- Include the reconciliation, the duplicate groups, the per-capability receipt class and limitations, and checksums for any redistributable source and tests. A reader must be able to recount the headline from the export alone.

- Verify archive byte counts and hashes before temporary links expire, and state plainly when durable storage is not done and whose step finishes it. A linked archive is a bridge, not durable storage.

- Lead the report with one plain sentence on what can genuinely be invoked and reproduced now. Then give the separated counts, the unique capability estimate, the receipt split, and the single next unlock.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Sample a few records from each receipt class and re-run their entrypoints before publishing, so a stale registry status surfaces before a recipient finds it.

- Track the unique capability count over time beside the record count, so progress toward real capability stays visible when catalog growth is faster.

- Rank the blocked remainder by the single unlock that frees the most records, such as one credential or one host connection, and present that as the next decision.
