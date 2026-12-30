# Offline skill bundle review

This implements queue 5 from the ULTRA program. The scanner inventories an explicitly selected local directory and produces a review queue. It does not fetch, import, execute or install any bundle component. It makes no registry changes. Every result has `activation` set to false. This work contributes zero new executable routes.

## Review one directory

From the trusted checkout run `python3 -I -B pocket.py vet-skills skill` to inspect the project's skill. Replace `skill` with a dedicated bundle directory. Keep the selected bundle outside the import path. Do not run the command from inside an untrusted bundle. Exit status 0 means REVIEW and 4 means INCOMPLETE or unavailable input.

For direct Python integration the following command prints the same project inventory.

```sh
python3 -I -B - <<'PY'
from pathlib import Path
import json, sys
sys.path.insert(0, str(Path.cwd()))
from ultra.skills import scan
print(json.dumps(scan(Path("skill")), indent=2))
PY
```

- **REVIEW** means the eligible text was processed. It conveys no permission to use the skill, even when the findings list is empty.
- **INCOMPLETE** means the directory could not be inspected fully. Resolve the entries in `issues` before relying on coverage. Redacted names point to the containing directory. A stop at a global limit can leave the remainder unlisted.
- **review_order** prioritizes incomplete files, then priority signals and activation surfaces. Each record has a relative path, raw byte SHA-256, byte count, surface, coverage flag and findings. The scanner omits matched source text, absolute paths and exception details. Treat filenames as untrusted data and keep receipts private.
- **same_skill_bytes_as** maps byte-identical SKILL.md copies to a deterministic representative. Conventional `skills/` paths take precedence. A duplicate retains its own findings and file mode checks.
- **priority** includes possible instruction overrides, concealed actions, assumed consent, secret transfers, remote instructions and install triggers. Defensive examples still appear. Review each match in context.
- **surface** identifies hooks, agent and plugin configuration, MCP manifests, script files, executable mode, invisible formatting characters and decoded activation keys in JSON. File-level findings use line 1. **context** includes network, credential, install, shell and encoded-text mentions. Text line numbers start at 1.

## Resume a review

Keep the first inventory outside the bundle. With the first full JSON result saved as `review.json`, use `python3 -I -B pocket.py vet-skills skill --previous review.json`. This returns a comparison. Save a fresh full inventory for the next comparison.

For the Python API, run `scan(root)` again after changes. Pass the two complete parsed inventory objects to `ultra.skills.diff(previous, current)`. It recomputes counts, review order and digests and raises `ValueError` for inconsistent receipts. `review_first` prioritizes added or changed files. `unchanged` includes only paths with identical content and findings. When either inventory is incomplete, missing paths are reported under `unseen` and no deletion is inferred.

The inventory hash uses compact sorted JSON, UTF-8 and the inventory fields excluding `inventory_sha256`. It detects accidental change. A person who modifies a receipt can also recompute its digest. Keep the original through a trusted channel. Compare snapshots from the same source and review source provenance separately.

## Verification

```sh
env -i PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -I -B tests/test_skills.py
```

On Python 3.13.5 all 20 authored tests passed with a scrubbed environment. The synthetic scale fixture contained 1,062 SKILL.md files plus two manifest surfaces. The scanner identified 931 distinct skill contents and 131 copies. After two edits, one addition and one removal, the diff reported all four paths correctly and 1,061 unchanged files. The suite also covers multiline instructions, Unicode normalization, duplicate and deeply nested JSON, file changes during reads, symlinks, hard links, special files, excluded sensitive names, malformed data, budget exhaustion, receipt tampering and unsupported platforms.

The [current skill receipt](receipts/skill.json) covers the revised 3,042-byte project skill. It returned REVIEW with two contextual mentions of credentials, no priority findings, no coverage issues and no activation. This is a static reading of the project skill. The external ECC collection was unavailable. Rerun after any file change.

The earlier ECC and other bundle counts in `ultra/skills-bundle-vet.md` describe a different historical review. Those external artifacts were not scanned in this run.

## Limits

The runtime requires standard Python 3.10+ on POSIX with descriptor-relative directory access and no-follow support. Unsupported platforms return INCOMPLETE. Traversal refuses symlinks, hard-linked files, alternate devices, special files, unsafe names, likely credential paths, unrecognized file types and hidden entries outside a small allowlist. Use a dedicated offline local snapshot. Filename exclusions cannot identify every secret in an otherwise ordinary text file. Keep unrelated files, secrets and VCS state outside the review directory.

The limits are 12,000 directory entries, 2,048 directories, 16 nested directory levels, 4,096 files, 512 KiB per file and 24 MiB total. Text checks stop at 500,000 lines, 8,192 characters per line, 128 findings per file, 12,000 total findings or 1,024 issues. JSON nesting is bounded at 48 levels. Receipt paths have a 384-byte limit.

The English-first rules use normalized text and limited cross-line matching. Quoted examples can trigger findings. Obfuscation, other languages and behavior encoded in dependencies can go undetected. JSON receives additional checks for escaped activation keys, nesting and duplicate keys. Other formats receive lexical checks only. File identity checks detect some changes during traversal. They cannot create an atomic snapshot or guard against a hostile filesystem. No result replaces a human review of code, permissions, licensing and destinations.
