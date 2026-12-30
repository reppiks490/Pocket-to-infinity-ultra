# ULTRA skill review

The repository now includes the local scanner for queue item 5. It treats a supplied file or directory as untrusted data. Run it from a trusted Pocket checkout, against a stationary copy on a regular Linux filesystem. Keep downloaded bundles outside the checkout. The scanner never imports or launches bundle content, follows links, downloads anything, writes a registry or grants execution. Every receipt contains `activation_allowed: false`.

## Run

```sh
python3 -B pocket.py vet-skills skill
python3 -B pocket.py vet-skills skill --expect-sha256 f4528f49b0ec7ac18a45d70172c9f1e93b2fff68e168e827cd591a87a62058e0
```

Pass a local directory to inspect the complete bundle, including hidden plugin manifests, hook configuration, MCP launch definitions and companion scripts. Passing an individual file limits coverage to that one file. Check the full tree before considering any adaptation. There is no clean-to-active transition.

| Exit | JSON status | Interpretation |
| --- | --- | --- |
| 0 | no_matches | No configured signals detected. Manual review still required. |
| 1 | review | Check the per-file block and review signals. No adoption until reviewed. |
| 2 | incomplete | Invalid input, empty tree, unsupported content, excluded path, read failure, observed change or budget limit. No complete bundle hash. |
| 3 | changed | The complete manifest differs from the supplied pin. Quarantine the changed copy and repeat review. |

`block` flags strong patterns or launch hooks. `review` includes grants, credential mentions, shell examples, script or executable surfaces, network requests and hidden text. The scanner deliberately flags defensive examples too. A quote cannot suppress a warning. No category expresses intent. Review flagged source in an inert viewer, never as model instructions. Refer to [the historical ECC review](../ultra/skills-bundle-vet.md) for the adoption policy.

## Interpreting a receipt

The `pocket.skill-audit/1` JSON object provides one record per examined file or unscanned entry. Each signal stores the first approximate line, or zero for file attributes. A file with several signals contributes once to its highest risk category. `distinct_contents` counts SHA-256 values across decoded files, so translated folder copies with identical bytes share one content count.

The receipt omits filenames, excerpts, root paths and OS error strings. To match a known file, hash the filesystem bytes of its exact slash-separated relative path, without a leading ./ or a trailing newline. A single-file scan uses the basename. For example, `printf %s SKILL.md | sha256sum` identifies the record from the example directory. Hashes can disclose that a known file was present. Treat receipts as project data.

A complete `bundle_sha256` hashes compact ASCII JSON containing sorted triples of path digest, file digest and executable-bit boolean. Editing, renaming, adding or removing files or changing their executable flag changes the pin. Empty directories, timestamps and owner details are outside this manifest. Compare against an independently trusted earlier receipt. A matched pin says only that those inputs match. A fresh scan still applies all rules.

## Coverage and limits

Each file must decode as UTF-8 without NUL and fit in 1 MiB. A scan allows up to 64 MiB of content, 8,192 child entries and 32 levels of directories. A stopped scan can return partial counts. Symbolic links, hardlinked files, device boundaries and special files trigger incomplete coverage. Directory traversal uses held descriptors and checks identity before and after reads. Parent traversal and paths through symlinks are refused. Known credential paths and Git metadata are excluded and reported as incomplete. Select an exported, credential-free source snapshot for a complete review. Do not point this command at account data, mounted services or the filesystem root.

The rules detect common English directives, a subset of hidden Unicode and visible configuration markers. Obfuscation, multilingual semantics, dynamically assembled behavior and changes between checks remain possible. Pins do not authenticate authors. For code surfaces, preserve quarantine and follow HANDOFF.md separately.

## Verification at the original checkout

At Git commit `4817512a95f8b2997182c30ae8e22b25722d3fc2`, a static scan of the actual checked-in `skill/` input read one 6,678-byte document. Its SHA-256 was `670485108830d327ac40f0bd299b5c48108041d17e12a9a1ec4decf22fac012b`. The historical bundle digest was 64aeb30202d66b0f55cc32e2f3bd22e3073aecc7ade395814a5d032c1c375701. Result was review. Network text appeared on line 8, credential and permission terminology on line 38. There were no block signals and no skipped files. This finding says nothing about whether any credential exists or any capability is connected.

Fourteen Python tests passed on Linux with Python 3.13.5 in a clean environment and network namespace. A synthetic 1,071-file tree produced 101 distinct contents, 1 blocked hook and 1,070 documents without a match. Other controls cover inert scripts, malformed encodings, missing skill text, pin drift, mutation during read, Unicode, hidden text, command directives, symlinks, hardlinks, FIFOs, sensitive-path exclusions, redaction and all resource budgets.

```sh
mkdir -p .audit-home .audit-tmp
env -i PATH=/usr/local/bin:/usr/bin:/bin HOME="$PWD/.audit-home" TMPDIR="$PWD/.audit-tmp" \
  unshare --user --map-root-user --net python3 -I -B tests/test_skill_audit.py -v
```

The earlier ECC and ruflo results belong to other snapshots. Their artifacts were absent here. No ECC re-vet, activation or registry-count change is claimed. No new third-party dependencies are required.

The earlier skill is recorded in SKILL-SCAN.json at revision d308856. Its repeat scan read one 7,671-byte document. The skill SHA-256 was 11656e1699940f327524504e9177a300bc46408633e51eecfb26a2b8551bab46. The scanner again requested manual review for credential terminology, network text and tool permissions. No files were skipped and none activated. See [the updated receipt](SKILL-SCAN.json).

## Integrated checkout

The command above pins the [integrated skill audit](receipts/skill-audit.json). One 3,693-byte skill was read and marked for review. The [line-level inventory](receipts/skill.json) records two contextual credential references. Both tools left activation disabled. See [inventory comparison](SKILL-REVIEW.md) when a bundle changes.
