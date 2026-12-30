# Reproducible 207-tool reviewed local source handoff

The source snapshot includes all 201 already verified source/test/example files
needed by the existing single local MCP, plus a setup guide and per-member
pinned manifest (203 ZIP members). It is deliberately separate from the
unrestored large archive, hosted Galaxy, catalog-only items and native provider
permissions. Nothing is installed, and the tool count does not change.

From an authorized checkout containing the pinned source and this release
folder, run:

    python -I -B portable_release/build_release.py build
    python -I -B portable_release/build_release.py verify
    python -I -B portable_release/build_release.py extract

The first command creates only `pocket-ultra-207-source.zip` in the current
directory and refuses an existing file. The second verifies that fixed file
against the independently pinned manifest and canonical stored ZIP bytes.
The third verifies first and creates only a new `pocket-ultra-207-source/`
directory, refusing an existing destination. It does not run the extracted
code, install dependencies or configure a host. The included START_HERE.md
explains the normal authorized local stdio setup. The operations are fixed;
there is no general archive extraction or path argument, and no archive
contents are executed by the builder.

The manifest pins the exact 201 source members at the stated revision.
Any missing, modified or extra file in a selected portable source directory
is refused. Unrelated root/legacy offline/other worker files are never copied.
Source snapshots are not updated automatically when later source changes:
create a new reviewed version instead of altering manifest hashes casually.

Verification:

    python -I -B portable_release/verify_release.py
    python -I -B portable_release/verify_release.py --quick

Full verification rebuilds repeatedly, compares every extracted byte, rejects
nonconforming archives and source candidates, initializes a clean local MCP,
executes a small real cross-tool synthetic report, then replays the entire
existing regression plus the prior three task and frozen materializer checks.
Quick mode stops before the full regression; it is not full qualification.
Runtime and system dependencies are not bundled; use the reference-compatible
environment listed in START_HERE. SHA-256 provides byte identity, not publisher
authentication or a universal host permission.

No external release upload, automatic installation, paid provider invocation,
large-private-archive download or hosted app change is performed.
