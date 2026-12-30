# Offline restore and release verification

The release body is separate from the Git checkout. Use the checked-out `restore.py` against a **local** release directory containing its manifest and all parts. Keep downloaded material quarantined. No downloaded Python, hooks, shell commands, model entrypoints or credentials are needed. Restore never starts the CLI, activates a package, installs a wheel, makes a request or changes a registry status.

## Usage

For a digest check without reassembly on disk or decompression, run

```sh
python3 -I -B restore.py --parts-dir "$HOME/parts" --verify-only
```

The result `VERIFIED_DIGESTS` means every part and the ordered archive stream match the manifest. It does not establish archive safety, signer identity or successful activation. Compare the reported manifest digest against an independent trusted record. Supply that digest with `--manifest-sha256` to reject the wrong manifest before opening any part. Anyone able to replace both the body and its checksum list could otherwise pass verification.

For a snapshot that **includes** the U1 registry, run the following with a new destination in an existing trusted parent directory. Use the frozen counts from the actual release when they differ.

```sh
python3 -I -B restore.py --parts-dir "$HOME/parts" --dest "$HOME/pocket-restored" \
  --expect-records 9346 --expect-local 707 --expect-remote 293
```

For a body containing only references and environments, omit the three count flags. A missing registry with any count flag is a hard failure. Counts read `index/catalog.sqlite` immutably with read-only and untrusted-schema settings. The registry must be a clean standalone snapshot, without a WAL or journal, and have a real records table with unique non-null IDs. The counts check covers declared records only. It grants no execution privileges.

Pass `--files-sums FILES.sha256` to check a separate trusted list of individual regular files under the staged body, one SHA-256 and relative path per line. Place the list in the parts directory, separate from the release manifest. This validates the listed files only. Directory hashes, links, duplicates and escape paths are refused. Reports state the list digest and number of checked files when used.

## Contract and failure handling

- `SHA256SUMS` or the filename from `--sums` must contain exactly one checksum for a complete `.tar.zst` or `.tar.gz` file plus checksums for a single numbered sequence. A whole archive file need not exist. Supported names include `part-000`, `archive.tar.zst.part001` and GNU split names such as `archive.tar.zst.part-aa`. Use one prefix throughout. Start at 0 or 1, or at all a's for fixed-width letter suffixes. Empty lines and comments are allowed. Both text and binary checksum markers are accepted.
- The script reads in 1 MiB chunks. It verifies part digests and the complete archive digest while staging one private compressed copy, then decodes that same copy. No part or previously assembled archive is rewritten. The anonymous copy lives on the destination filesystem. Reserve space for the compressed copy and expanded body, plus file system overhead and any optional file-check index. Apply the program's free-space thresholds before a real restore.
- Full extraction uses Linux with libc `renameat2` and `/usr/bin/zstd` or `/usr/bin/gzip` for the selected format. Decoders run with a minimal environment. Defaults allow at most 1,000 parts, 128 GiB of regular file data and two million archive members. `--max-bytes` and `--max-members` can reduce the latter limits. The decoder caps the zstd window at 128 MiB. Archive metadata headers are bounded. Global PAX and sparse entries are unsupported. The code uses Python tarfile parsing internals for the header limits, so repeat the suite when changing Python versions.
- Extraction rejects traversal, devices, pipes, conflicting writes, truncated streams, missing tar end markers and nonzero trailing data. The staged tree receives private file modes without elevated permission bits. It preserves owner execute permission on executable files. Hard links require earlier regular members. Relative symlinks may ascend only at the beginning of a target and must stay inside the root. Absolute targets are restricted to system Python interpreter links under `activated/<name>/venv/bin/python*`. Symbolic links are created last and never traversed to write a file. A valid link can still dangle on another machine. Recheck every environment before use.
- Success publishes the entire staged tree atomically without replacing even an empty destination. The JSON result is `RESTORED_QUARANTINED`. On refusal, inspect stderr and the nonzero exit status. A part digest failure names the affected part so it can be fetched separately. Never bypass a whole-archive mismatch. A hard interruption may leave a hidden staging directory. No existing workspace should be merged or replaced by the restore tool. Smoke validation and any registry activation require their own review and approval.

## Verification receipt

Tested on Linux, Python 3.13.5, SQLite 3.46.1 and zstd 1.5.7 in a fresh network namespace with a scrubbed environment. The following reproduces the offline test without third-party Python packages. The shell must support user and network namespaces. Use a trusted checkout and a private temporary directory on the home disk.

```sh
mkdir -p "$HOME/pocket-test-tmp"
env -i PATH=/usr/local/bin:/usr/bin:/bin HOME="$HOME" TMPDIR="$HOME/pocket-test-tmp" \
  unshare --user --map-root-user --net python3 -I -B tests/test_restore.py -v
```

All 12 test groups passed, including the zstd test. A synthetic archive containing a 2,000,000-byte file was split into 12 parts with reversed manifest order. The restore verified long PAX names, hard links, internal symlinks, versioned interpreter links, output bytes and restricted modes. Other tests covered gzip, checksum-only mode, per-file validation, corrupt parts and archives, unsafe paths, links, size limits, destination preservation and SQLite mismatches. Test fixtures were generated locally. No production body or external service was used. This verification adds zero activated records and zero downloaded artifacts to the catalog.
