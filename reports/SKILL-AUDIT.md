# ULTRA skill review

The repository now includes the local scanner for queue item 5. It treats a supplied file or directory as untrusted data. Run it from a trusted Pocket checkout, against a stationary copy on a regular Linux filesystem. Keep downloaded bundles outside the checkout. The scanner never imports or launches bundle content, follows links, downloads anything, writes a registry or grants execution. Every receipt contains `activation_allowed: false`.

## Run

```sh
python3 -B pocket.py vet-skills skill
python3 -B pocket.py vet-skills skill --expect-sha256 9aaadcb7a78c160c2cf2019b074fee355db14b84bc25cf53449c7e1993f48ceb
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

The previous refreshed skill was pinned as 31549c573f74841d2519a01824e450811f6e91002ef32ff95908cce6374379b1. Its repeat scan read one 7,671-byte document. The skill SHA-256 was 11656e1699940f327524504e9177a300bc46408633e51eecfb26a2b8551bab46. The scanner again requested manual review for credential terminology, network text and tool permissions. No files were skipped and none activated. The next revision clarifies the historical/current boundary and approval gates. Its 8,746-byte skill SHA-256 is 8fd9b2aea0d559558000ba5ff22c1c80880118bce7979108a5029d4e7f3c622c; scanner result review, no block or skipped files, activation false. Current pin yields review; prior pin yields changed. See [the updated receipt](SKILL-SCAN.json).

The post-merge native declaration boundary adds no authority. At owner main 37667d3f131c3b0dc137ad521f63d0718cf19c2c, a new static scan of this revised skill read 9285 bytes, file SHA-256 299569f250467fe801592c374389fceaa0233b3dc65a1aab38d8409cad561194, bundle 22c09947681c405b4cb6261cd0e4ce5f6ed7f8755307a343d6a8d957f7ead784. Current pin returned review, the previous pin returned changed; no skipped or blocked files, activation false. No recovered native code was executed.

A further revision clarifies discovery-only requests and typed failure receipts as non-authorizing evidence. Static skill scan read 10164 bytes; file SHA-256 fa4a58e87f617043ea900b0fb24836337e54ad7d7daebf5e184f0ab90a530dab; current bundle 9aaadcb7a78c160c2cf2019b074fee355db14b84bc25cf53449c7e1993f48ceb, review, activation false, no skipped/block. Prior bundle returned changed. No tool or native invocation was performed as part of this scan.

The chart declaration boundary at main 12b3935e3c3bb140bb1099c3bec0dddddfea5d8e distinguishes eight native plot IDs and MCP aliases from the 83 ULTRA offline routes. Static scan of this skill read 10,671 bytes; file SHA-256 8a362f4569068d7025d9fae9c60c9c97cf3c380e006a39e43dd5c10e479bc7da, bundle b703dbb929c7f93113ff0ac638dee6e7f359f5b596b0918e3b6883df4c7bf174. Current pin review, previous pin changed, no skips/block, activation false. No chart or recovered native code was executed.
