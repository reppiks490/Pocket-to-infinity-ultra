# Restore a local split archive

Use a trusted checkout, Python 3.10 or later on Linux, a mounted `/proc`, a filesystem supporting atomic `renameat2(RENAME_NOREPLACE)`, and host `/usr/bin/zstd`. No package install or network access occurs. The script restores data to a new directory. It does not import restored code, execute a smoke test, inspect a database or mark a record invocable.

## Check the inputs

Put the already obtained parts and checksum manifest in one private directory. An example layout uses `SHA256SUMS`, `part-000`, `part-001` and `part-002`. A checksum file contains one line for the entire compressed archive and one for every part. Each line contains the 64 hexadecimal SHA-256 digits, whitespace, an optional asterisk and a basename. Empty lines and lines starting with a hash sign are ignored.

- Exactly one name must end in `.tar.zst`. This line records the expected whole compressed digest. No file with that name is read or written.
- Part names use one consistent form, such as `part-000` or `pocket.tar.zst.part000`. An archive prefix must match the whole archive name exactly. The script orders by increasing integer, starting at zero or one. Duplicate entries, repeated ordinals, gaps, unknown records and path components are refused.
- Use the trusted digest recorded independently by the archive producer. A checksum list supplied alongside untrusted parts cannot establish their origin. If you have the independent whole digest, include `--expected-sha256` on both commands. The manifest's whole digest is mandatory even without this option.

## Verify before restoring

Run these commands from the trusted checkout. Substitute your actual source directory, independent checksum and a fresh output name. Use direct paths without symlinks or parent traversal. The destination parent must exist and be private to the owner.

```sh
python3 -I -B restore.py --parts-dir /data/pocket-parts --expected-sha256 "$POCKET_WHOLE_SHA256" --verify-only
python3 -I -B restore.py --parts-dir /data/pocket-parts --expected-sha256 "$POCKET_WHOLE_SHA256" --dest /data/pocket-body
```

The optional `--sums NAME` selects a different manifest basename in the parts directory. Verification streams the parts into a private temporary compressed spool, checks each part and the complete byte sequence, then sends only the verified spool to the local zstd process. The process receives a minimal environment and no user-supplied arguments. Verification checks every tar member, payload length, link destination, end blocks, trailing bytes and the decoder exit code.

`--verify-only` creates no output tree. It needs temporary free space equal to the compressed size in the parts directory. Supply `--dest` together with `--verify-only` to use another existing parent for staging. Full restore again verifies every byte and needs room under the destination parent for the compressed spool plus the restored contents. No assembled archive is left in the parts directory.

On success, stdout contains one JSON record with VERIFIED or RESTORED, archive digest, part count, byte totals and member counts. `executed` is false, indicating that no restored application or script ran. On failure, stderr reports the reason and names the affected part when possible. A mismatch stops before decompression. Retain all original parts and obtain a trusted replacement for damaged inputs.

## Scope and limits

- The script understands ordinary files, directories, restricted per-file POSIX extensions, GNU long names and selected relative symbolic links. Links are created last and normalized to direct, in-tree regular file targets. Absolute, dangling, chained and directory links fail. Hard links, devices, sparse files, global extensions, unsupported metadata and unusual paths fail. An archive containing external Python virtual environment links will need a fresh compatible export from the owner. Rebuild environments separately under the applicable approval process.
- Files are created with owner-only mode 0600 and directories with 0700, subject to the process umask. Original executable, set-ID, ownership and timestamp metadata are ignored.
- At most 128 parts of 2 GiB each, 96 GiB compressed, 128 GiB decoded, 12 GiB per payload, 1.5 million header entries and 1.5 million distinct paths are allowed. The name budget is 192 MiB, the path depth limit is 64 and at most 50,000 internal links are allowed. Decoder memory is capped at 128 MiB. Keep room for filesystem overhead and the in-memory path index.
- A private stage sits beside the requested output. Publication occurs only after completion. An existing file, symlink or directory, including an empty directory created during the operation, cannot be replaced. Normal errors and Ctrl-C unwind the staging context. A power loss or uncatchable kill may leave a private `.pocket-restore-*` directory. Inspect it before cleanup. Restart with a fresh destination if publication already occurred.
- The receipt covers the local compressed parts, whole archive and structural checks. The real archive body was unavailable for this test. Per-artifact hashes, license approvals and registry totals still require separate validation with the owner's frozen manifest. Keep restored code quarantined.

## Reproduce the checks

```sh
env -i PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -I -B tests/test_restore.py
```

All 17 synthetic tests passed with Python 3.13.5 and zstd 1.5.7. They include out-of-order numbered chunks, bad part and whole checksums, an independent pin mismatch, malformed manifests, invalid links, traversal, corrupted streams, long names, untrusted mode bits, bounded reads, decoder failure after valid output, Ctrl-C cleanup and races with empty and populated destinations. The fixtures are created locally by the tests.
