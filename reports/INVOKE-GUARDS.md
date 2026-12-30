# Offline invocation guard

`ultra.invoke.handle(root, found, rest)` accepts a matching list of registry dictionaries and the tokens after the selected ID. It returns the JSON-compatible response and an exit code. `inspect_entry(root, rec)` performs the metadata and path checks without starting the smoke. Its `runnable` flag means eligible to attempt in this runtime. Only a completed run provides execution evidence.

```sh
python3 pocket.py invoke 7866
python3 pocket.py invoke 7866 --run --timeout 45
python3 -I -B -S tests/test_invoke.py -v
```

## What can run

The allowlist comes from [Wave 1](REPORT-ACTIVATION-WAVE1.md), [U1](../ultra/REPORT-PHASE1-U1.md) and the original [invocation report](../ultra/REPORT-INVOKE-EXEC.md). Exactly one matched registry row and one entrypoint are required. The accepted status and type pairs are:

| Registry status | Entrypoint type | Required selection |
| --- | --- | --- |
| `invocable_now_activated_venv` | `activated_venv` | Wave 1 package name, venv_python and smoke |
| `invocable_now` | `python_venv` | U1 package, wave marker, python, smoke and lockfile |

The checks reject ambiguous names, unapproved packages or waves, quarantines, hard blocks, frontier IDs and arbitrary executable arguments. The only invocation flags are `--run` and one optional `--timeout` between 0.001 and 300 seconds. The default is 300 seconds. No package activation, environment installation, connector access or database change occurs here.

All paths are relative to the supplied root or absolute under it. The selected package must own `activated/<name>/smoke.py`, `venv/pyvenv.cfg`, the venv launcher under `venv/bin/`, and the U1 `requirements.lock.txt`. Real directories and regular, single-link smoke/configuration files are required. The launcher may use sibling Python symlinks ending at the same interpreter that runs Pocket. A different Python installation, copied executable or a relocated archive with stale absolute paths is refused. Inspect the restored registry and verified activation tree before using this command. This release does not rebase paths or reapprove packages.

## Runtime

The Linux runner combines the Bubblewrap boundary introduced in the sibling sandbox branch with an in-process seccomp filter. It requires root-owned, non-writable-by-group-or-others runtime paths, a non-setuid /usr/bin/bwrap with --ro-bind-fd, --ro-bind-data and sized tmpfs support, working namespaces and libseccomp.so.2. There is no fallback to direct execution. Metadata inspection checks prerequisites without probing namespaces. A blocked sandbox launch refuses the run.

Bubblewrap isolates network, PID, IPC and UTS namespaces and drops capabilities. The child sees a read-only interpreter, operating system libraries, zoneinfo, selected venv and smoke. There are no mounts of the caller's home, /etc, /proc or neighboring activations. The only work volume is an ephemeral 64 MiB tmpfs. The smoke copied from the no-follow descriptor must match the parent's digest before execution.

The child starts the verified host interpreter in isolated mode without site initialization or bytecode writes. It reads the bounded script copy, sets the selected venv prefix and appends its site-packages directory explicitly. This avoids automatic execution of .pth startup hooks. Packages depending on those hooks or subprocesses may need a separate review.

The Linux child requires libseccomp.so.2. An allowlist of system calls denies new network connections, subprocesses, exec and session changes before processing the smoke. On x86-64 and AArch64, pthreads in the same process are allowed and inherit this restriction. The child has no inherited standard input. HOME, TMPDIR, cache and working directory are new per call in /work. Ordinary Python writes are restricted to this scratch space. A bootstrap marker confirms guard setup and is removed before counting or hashing. The parent hashes each stream within the combined byte budget and discards the content as it drains. The truncation flag identifies overflow. Interrupted and timed-out runs also have partial digests. The entrypoint digest identifies the exact smoke bytes. The diagnostic JSON provides byte counts and termination details without echoing child streams, full registry rows, blocker prose, credentials or host paths. Interrupted or oversized jobs terminate as a process group.

| Code | Meaning |
| --- | --- |
| 0 | Information or successful smoke |
| 2 | Ambiguous match or invalid flags |
| 3 | Policy refusal |
| 4 | Entry files, runtime, isolation setup or cleanup unavailable |
| 124 | Deadline exceeded |
| 125 | Combined output exceeded 65,536 bytes |
| 130 | Interrupted |
| Other | Child exit code or signal translated to 128 plus signal number |

The child reserves 126 for bootstrap failure. Use the `termination` field to distinguish a normal child exit from a limit.

## Verification and limits

Sixteen tests passed on Linux x86-64 with Python 3.12 and 3.13, Bubblewrap and libseccomp. They use self-authored scripts and disposable directories, covering both registry forms, import isolation, private output, inactive status, duplicate records, cross-tree and symlink substitutions, malformed flags, unavailable isolation, rejected process and socket creation, inherited thread guards, temporary-home cleanup, timeout, interruption, output overflow, mount visibility, read-only filesystems, missing or untrusted sandbox executables, failed mount setup and digest accuracy. No live archive, third-party smoke or provider was exercised. No additional invocable records are claimed.

Use a trusted, independently verified local activation tree and interpreter. The path checks do not authenticate installed package bytes. Keep the activation tree and runtime under exclusive trusted control during invocation. Shared host library directories must contain no private data. The sandbox has file, scratch, time and output bounds, but does not provide a separate memory cgroup. The guard controls network and process creation for previously reviewed offline smoke scripts. The isolation boundary does not extend approval to arbitrary or quarantined code. Unsupported hosts can still inspect registry records.
