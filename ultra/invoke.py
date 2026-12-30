"""Run one reviewed, local smoke script. Registry discovery never launches a child."""
from __future__ import annotations

import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import time

WAVE1 = frozenset("vectorbt nautilus_trader ccxt edgartools openbb".split())
U1 = frozenset("""alpaca-py backtrader bytewax cvxpy databento dlt duckdb financedatabase
hftbacktest langgraph litellm mcp openai-agents optuna polars purgedcv pydantic-ai
pyqlib river ruptures scikit-learn shap statsforecast tsfresh yfinance""".split())
STATUS = {"invocable_now_activated_venv": "activated_venv", "invocable_now": "python_venv"}
MAX_BYTES = 65536
MAX_SECONDS = 300
LIMIT_CODE = 125
POLICY = "Only the recorded Wave 1 or U1 smoke can run. No arguments or online actions."
DENIED = "Blocked, unreviewed or quarantined record"
INVALID = "Invalid activated entrypoint or ambiguous metadata"
MISSING = "Missing, unsafe or incompatible local activation files"
UNSUPPORTED = "Offline isolation unavailable. Linux, trusted Bubblewrap and libseccomp.so.2 are required"


class Refusal(Exception):
    def __init__(self, reason, code=3):
        self.reason, self.code = reason, code


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate")
    return obj


def _one_entry(rec):
    value = rec.get("entrypoint")
    if isinstance(value, str):
        if len(value) > 65536:
            raise Refusal(INVALID)
        try:
            value = json.loads(value, object_pairs_hook=_unique)
        except (ValueError, RecursionError):
            raise Refusal(INVALID) from None
    if isinstance(value, list) and len(value) == 1:
        value = value[0]
    if not isinstance(value, dict):
        raise Refusal(INVALID)
    return value


def _package_name(value):
    if (not isinstance(value, str) or len(value) > 100
            or not re.fullmatch(r"[A-Za-z0-9_-]+(?:==[0-9]+(?:\.[0-9]+){1,3})?", value)):
        raise Refusal(INVALID)
    package = value.partition("==")[0].lower().replace("_", "-")
    return "nautilus_trader" if package == "nautilus-trader" else package


def _identity(rec):
    idx = rec.get("idx")
    status = rec.get("invoke_status")
    if type(idx) is not int or not 0 < idx <= 9326 or idx in {7879, 7887}:
        raise Refusal(DENIED)
    if status == "invocable_now_muse_native_or_connected":
        raise Refusal("Use the host connector for this record")
    if status == "public_api_no_key":
        raise Refusal("Use the separately authorised public API route")
    if not isinstance(status, str) or status not in STATUS:
        raise Refusal(DENIED)
    if any(rec.get(k) for k in ("quarantined", "blocked", "disabled")):
        raise Refusal(DENIED)
    label = " ".join(str(rec.get(k, "")) for k in ("name", "blocker", "installed_status", "status")).casefold()
    if re.search(r"hard[ _-]block|quarantin|mlfinlab|evilginx|not[ _-]activated|pending[ _-]vet", label):
        raise Refusal(DENIED)
    ep = _one_entry(rec)
    if ep.get("type") != STATUS[status]:
        raise Refusal(INVALID)
    first = ep["type"] == "activated_venv"
    if ep.get("wave") not in ((None, "1", 1, "Wave 1", "wave1", "W1") if first else ("ULTRA-U1", "U1", "u1")):
        raise Refusal(DENIED)
    package = _package_name(ep.get("name" if first else "package"))
    if package not in (WAVE1 if first else U1):
        raise Refusal(DENIED)
    if any(k in ep for k in ("args", "argv", "extra_args", "command", "env", "script", "cwd",
                              "python" if first else "venv_python")):
        raise Refusal(INVALID)
    return ep, package, ep.get("venv_python" if first else "python")


def _inside(root, value):
    if not isinstance(value, str) or not value or len(value) > 4096 or "\0" in value:
        raise Refusal(INVALID, 4)
    candidate = Path(value)
    if ".." in candidate.parts:
        raise Refusal(MISSING, 4)
    try:
        return candidate.relative_to(root) if candidate.is_absolute() else candidate
    except ValueError:
        raise Refusal(MISSING, 4) from None


def _regular(path, limit):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o022
            or not 0 < info.st_size <= limit):
        raise Refusal(MISSING, 4)


_BWRAP = Path("/usr/bin/bwrap")
_READY = b"POCKET-GUARDED\n"


def _trusted(path):
    for item in (path, *path.parents):
        info = item.lstat()
        if info.st_uid != 0 or info.st_mode & 0o022 or stat.S_ISLNK(info.st_mode):
            return False
    return True


def _runtime():
    if sys.platform != "linux" or not hasattr(os, "killpg") or not hasattr(os, "O_NOFOLLOW"):
        return False
    try:
        python = Path(sys.executable).resolve(strict=True)
        runtime = Path(sys.base_prefix).resolve(strict=True)
        if (not _trusted(_BWRAP) or not _BWRAP.is_file() or not os.access(_BWRAP, os.X_OK)
                or _BWRAP.stat().st_mode & 0o6000 or not _trusted(python)
                or not _trusted(runtime / "lib") or runtime == Path("/")
                or python.parent != runtime / "bin"):
            return False
        lib = ctypes.CDLL("libseccomp.so.2")
        return all(hasattr(lib, name) for name in ("seccomp_init", "seccomp_load",
                   "seccomp_syscall_resolve_name", "seccomp_rule_add", "seccomp_release"))
    except (OSError, RuntimeError):
        return False


def _validate(root, rec):
    ep, package, interpreter = _identity(rec)
    smoke = _inside(root, ep.get("smoke"))
    py = _inside(root, interpreter)
    if (len(smoke.parts) != 3 or smoke.parts[0] != "activated" or smoke.name != "smoke.py"
            or smoke.parts[1] not in {package, package.replace("-", "_")}
            or py.parent != smoke.parent / "venv/bin" or not re.fullmatch(r"python(?:3(?:\.[0-9]{1,2})?)?", py.name)):
        raise Refusal(MISSING, 4)
    if "home" in ep and _inside(root, ep["home"]) != smoke.parent / "home":
        raise Refusal(MISSING, 4)
    if root.resolve(strict=True) != root or not _runtime():
        raise Refusal(UNSUPPORTED if not root.is_symlink() else MISSING, 4)
    base = root / smoke.parent
    venv = base / "venv"
    for directory in (root / "activated", base, venv, venv / "bin"):
        info = directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_mode & 0o022:
            raise Refusal(MISSING, 4)
    _regular(root / smoke, 1024 * 1024)
    _regular(venv / "pyvenv.cfg", 16384)
    package_dir = venv / "lib" / ("python%d.%d" % sys.version_info[:2]) / "site-packages"
    for directory in (package_dir.parent.parent, package_dir.parent, package_dir):
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise Refusal(MISSING, 4)
    if "lockfile" in ep or package in U1:
        lock = smoke.parent / "requirements.lock.txt"
        if _inside(root, ep.get("lockfile")) != lock:
            raise Refusal(MISSING, 4)
        _regular(root / lock, 4 * 1024 * 1024)
    # Venv launchers are usually symlinks, sometimes via a sibling python3.
    # Pin the actual executable to the current trusted interpreter. Never execute
    # a registry path, another venv, a copied lookalike or an arbitrary binary.
    target = root / py
    trusted = Path(sys.executable).resolve(strict=True)
    for _ in range(5):
        if not target.is_symlink():
            break
        link = target.readlink()
        next_target = Path(os.path.abspath(target.parent / link))
        if next_target.parent != target.parent:
            if next_target not in {Path(sys.executable), Path(sys._base_executable), trusted}:
                raise Refusal(MISSING, 4)
            target = next_target
            break
        target = next_target
    if target.resolve(strict=True) != trusted or not os.access(trusted, os.X_OK):
        raise Refusal(MISSING, 4)
    return dict(type=ep["type"], name=package, package=package,
                wave="U1" if package in U1 else "W1", python=str(py),
                smoke=str(smoke), dir=str(smoke.parent))


def _inspect(root, rec):
    try:
        if not isinstance(rec, dict):
            raise Refusal(INVALID)
        return _validate(root, rec), "Ready for isolated smoke", 0
    except Refusal as exc:
        return None, exc.reason, exc.code
    except (ValueError, RuntimeError, OSError, TypeError, AttributeError):
        return None, MISSING, 4


def inspect_entry(root: Path, rec: dict) -> dict:
    entry, reason, code = _inspect(Path(root).absolute(), rec)
    return {"runnable": code == 0, "reason": reason, "entrypoint": entry}


# The host starts this fixed bootstrap with no site initialization. No .pth,
# sitecustomize, user-site or registry-provided code runs before confinement.
_CHILD = r'''
import ctypes as c, errno, os, resource, sys, hashlib
from pathlib import Path
def guard():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32*1024**2, 32*1024**2))
    resource.setrlimit(resource.RLIMIT_CPU, (301, 302))
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint]
    lib.seccomp_load.argtypes = [c.c_void_p]
    lib.seccomp_release.argtypes = [c.c_void_p]
    # Positive allowlist. No networking, inherited sockets, process creation,
    # signaling other processes, session changes, exec or io_uring.
    ctx = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not ctx:
        raise RuntimeError()
    allowed = """
    read pread64 readv write writev pwrite64 close lseek fstat fstat64
    stat stat64 lstat lstat64 newfstatat fstatat64 statx readlink readlinkat
    access faccessat faccessat2 getcwd getdents getdents64
    open openat ftruncate mkdir mkdirat unlink unlinkat rename renameat renameat2
    fcntl fcntl64 flock fsync fdatasync statfs fstatfs dup dup2 dup3
    brk mmap mmap2 mremap munmap mprotect madvise msync
    rt_sigaction rt_sigprocmask rt_sigreturn sigaltstack futex futex_time64
    wait4 clock_gettime clock_gettime64 gettimeofday nanosleep clock_nanosleep
    clock_nanosleep_time64 getpid gettid getppid getuid getgid geteuid getegid
    getresuid getresgid uname sysinfo getrandom sched_getaffinity sched_yield
    getrusage getrlimit prlimit64 times umask poll ppoll select pselect6
    eventfd2 epoll_create1 epoll_ctl epoll_wait epoll_pwait pipe pipe2
    exit exit_group restart_syscall set_robust_list rseq membarrier
    """
    try:
        for name in allowed.split():
            nr = lib.seccomp_syscall_resolve_name(name.encode())
            if nr >= 0 and lib.seccomp_rule_add(ctx, 0x7fff0000, nr, 0):
                raise RuntimeError()
        # Numerical runtimes use pthreads. Limit clone to a shared thread group
        # with shared memory on architectures with the flags in argument 0.
        # The opaque clone3 argument cannot be filtered safely, so have libc
        # fall back to clone, exactly as on older Linux kernels.
        if os.uname().machine in ("x86_64", "aarch64"):
            class Match(c.Structure):
                _fields_ = [("arg", c.c_uint), ("op", c.c_int),
                            ("mask", c.c_uint64), ("value", c.c_uint64)]
            lib.seccomp_rule_add_array.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint, c.POINTER(Match)]
            thread_vm = 0x10000 | 0x100
            match = Match(0, 7, thread_vm, thread_vm)  # SCMP_CMP_MASKED_EQ
            nr = lib.seccomp_syscall_resolve_name(b"clone")
            if nr < 0 or lib.seccomp_rule_add_array(ctx, 0x7fff0000, nr, 1, c.byref(match)):
                raise RuntimeError()
            nr = lib.seccomp_syscall_resolve_name(b"clone3")
            if nr >= 0 and lib.seccomp_rule_add(ctx, 0x00050000 | errno.ENOSYS, nr, 0):
                raise RuntimeError()
        if lib.seccomp_load(ctx):
            raise RuntimeError()
    finally:
        lib.seccomp_release(ctx)

try:
    guard()
    venv = Path(sys.argv[1])
    expected = sys.argv[2]
    scratch = Path.cwd()
    runtime = Path(sys.base_prefix).resolve()
    site = venv / "lib" / ("python%d.%d" % sys.version_info[:2]) / "site-packages"
    if site.exists() and site.resolve() != site:
        raise ValueError()
    with (venv.parent / "smoke.py").open("rb") as handle:
        source = handle.read(1024*1024+1)
    if not 0 < len(source) <= 1024*1024 or hashlib.sha256(source).hexdigest() != expected:
        raise ValueError()
    sys.prefix = sys.exec_prefix = str(venv)
    sys.path.append(str(site))
    script = str(venv.parent / "smoke.py")
    sys.argv = [script]
    # Restrict ordinary Python file I/O as defense in depth. This is not a
    # filesystem sandbox against arbitrary native extensions.
    def audit(event, args):
        if event == "open" and not isinstance(args[0], int):
            path = Path(os.fsdecode(args[0])).resolve()
            write = args[2] & (os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_RDWR | os.O_APPEND)
            roots = (scratch,) if write else (scratch, venv, runtime / "lib", Path("/usr/share/zoneinfo"))
            if not any(path.is_relative_to(d) for d in roots) and path != Path("/dev/null"):
                raise PermissionError()
        elif event in ("os.remove", "os.rename", "os.mkdir", "os.rmdir"):
            for p in args[:2] if event == "os.rename" else args[:1]:
                if not Path(os.fsdecode(p)).resolve().is_relative_to(scratch):
                    raise PermissionError()
    sys.addaudithook(audit)
    os.write(1, b"POCKET-GUARDED\n")
except BaseException:
    os._exit(126)
exec(compile(source, script, "exec"), {"__name__":"__main__", "__file__":script, "__package__":None})
'''


def _stop(child):
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except OSError:
        child.kill()
    child.wait(timeout=3)


def _collect(child, deadline, stats):
    """Count bytes, discarding child content immediately. Bound both pipes together."""
    count = 0
    marker = bytearray()
    hashes = {"stdout": hashlib.sha256(), "stderr": hashlib.sha256()}
    for key in hashes:
        stats[key+"_bytes"] = 0
        stats[key+"_truncated"] = False
    try:
        with selectors.DefaultSelector() as sel:
            for stream in (child.stdout, child.stderr):
                sel.register(stream, selectors.EVENT_READ)
            while sel.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return 124, count, "TIMEOUT"
                for key, _ in sel.select(remaining):
                    block = os.read(key.fd, 8192)
                    if not block:
                        sel.unregister(key.fd)
                        continue
                    name = "stdout" if key.fileobj is child.stdout else "stderr"
                    if name == "stdout" and len(marker) < len(_READY):
                        n = len(_READY) - len(marker)
                        marker.extend(block[:n])
                        block = block[n:]
                    chunk = block[:MAX_BYTES-count]
                    hashes[name].update(chunk)
                    stats[name+"_bytes"] += len(chunk)
                    stats[name+"_truncated"] = len(block) > len(chunk)
                    count += len(block)
                    if count > MAX_BYTES:
                        return LIMIT_CODE, count, "OUTPUT_LIMIT"
        exit_code = child.wait(timeout=max(0, deadline - time.monotonic()))
        if marker != _READY or exit_code == 126:
            return 4, count, "OFFLINE_GUARD_OR_BOOTSTRAP_FAILED"
        if exit_code < 0:
            return 128 - exit_code, count, "SIGNAL"
        return exit_code, count, "EXIT"
    except subprocess.TimeoutExpired:
        return 124, count, "TIMEOUT"
    except KeyboardInterrupt:
        return 130, count, "INTERRUPTED"
    finally:
        stats["network_isolated"] = marker == _READY
        for channel, digest in hashes.items():
            stats[channel+"_sha256"] = digest.hexdigest()
        if child.returncode is None:
            _stop(child)
        child.stdout.close()
        child.stderr.close()


def _sandbox(venv_fd, source_fd, digest):
    python = str(Path(sys.executable).resolve(strict=True))
    cmd = [str(_BWRAP), "--die-with-parent", "--unshare-net", "--unshare-pid",
           "--unshare-ipc", "--unshare-uts", "--cap-drop", "ALL"]
    paths = {Path("/usr/lib"), Path("/usr/lib64"), Path("/usr/share/zoneinfo"),
             Path(sys.base_prefix).resolve(strict=True) / "lib"}
    for path in sorted(paths):
        if path.exists():
            if not _trusted(path):
                raise Refusal(UNSUPPORTED, 4)
            cmd += ["--ro-bind", str(path), str(path)]
    for name in ("/lib", "/lib64"):
        path = Path(name)
        if path.is_symlink() and path.resolve() in paths:
            cmd += ["--symlink", str(path.resolve()), name]
        elif path.is_dir() and _trusted(path):
            cmd += ["--ro-bind", name, name]
    # No host HOME, /etc, /proc, credentials, registry or adjacent activations.
    return cmd + ["--ro-bind", python, python, "--dev", "/dev",
                  "--ro-bind-fd", str(venv_fd), "/item/venv",
                  "--ro-bind-data", str(source_fd), "/item/smoke.py",
                  "--size", "67108864", "--tmpfs", "/work",
                  "--dir", "/work/home", "--dir", "/work/tmp", "--dir", "/work/cache",
                  "--remount-ro", "/", "--chdir", "/work", "--",
                  python, "-I", "-S", "-B", "-X", "utf8", "-c", _CHILD, "/item/venv", digest]


def _run(root, entry, timeout):
    start = time.monotonic()
    env = {"HOME": "/work/home", "TMPDIR": "/work/tmp", "XDG_CACHE_HOME": "/work/cache",
           "LANG": "C.UTF-8", "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
           "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
           "POLARS_MAX_THREADS": "1", "RAYON_NUM_THREADS": "1"}
    flags = os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open(root / entry["smoke"], flags | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mode & 0o022:
            raise Refusal(MISSING, 4)
        data = source.read(1024*1024+1)
        if not 0 < len(data) <= 1024*1024:
            raise Refusal(MISSING, 4)
        digest = hashlib.sha256(data).hexdigest()
        source.seek(0)
        vfd = os.open(root / entry["dir"] / "venv", flags | os.O_DIRECTORY)
        try:
            cmd = _sandbox(vfd, fd, digest)
            child = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, start_new_session=True, cwd="/",
                                     env=env, close_fds=True, pass_fds=(fd, vfd), umask=0o077)
        finally:
            os.close(vfd)
    stats = {}
    code, count, reason = _collect(child, start + timeout, stats)
    return dict(exit_code=code, timed_out=reason == "TIMEOUT", timeout_seconds=timeout,
                duration_seconds=round(time.monotonic()-start, 3), termination=reason,
                env_keys=sorted(env), cwd="ephemeral", offline_guard="bubblewrap+linux-seccomp",
                runner="bubblewrap", filesystem="read-only venv and smoke, ephemeral tmpfs",
                trading_authorized=False, external_actions=False, entrypoint_sha256=digest,
                output_limited=reason == "OUTPUT_LIMIT", observed_bytes=count,
                output_withheld=True, **stats)


def _parse(rest):
    timeout = None
    run = False
    words = iter(rest)
    for word in words:
        if word == "--run" and not run:
            run = True
        elif (word == "--timeout" or word.startswith("--timeout=")) and timeout is None:
            value = next(words, "") if word == "--timeout" else word.split("=", 1)[1]
            if not re.fullmatch(r"\d{1,3}(?:\.\d{1,6})?", value):
                raise ValueError()
            timeout = float(value)
            if not math.isfinite(timeout) or not 0.001 <= timeout <= MAX_SECONDS:
                raise ValueError()
        else:
            raise ValueError()
    if timeout is not None and not run:
        raise ValueError()
    return run, timeout or float(MAX_SECONDS)


def _summary(rec):
    """No raw fields from the database go to the terminal."""
    idx = rec.get("idx")
    status = rec.get("invoke_status")
    known = set(STATUS) | {"downloaded_quarantined_pending_vet_activation",
                           "invocable_now_muse_native_or_connected", "public_api_no_key"}
    return dict(idx=idx if type(idx) is int and 0 < idx <= 2**63-1 else None,
                invoke_status=status if isinstance(status, str) and status in known else "other")


def handle(root: Path, found: list[dict], rest: list[str]) -> tuple[dict, int]:
    """CLI result and exit code for an already matched invoke_registry lookup."""
    if not found or any(not isinstance(row, dict) for row in found):
        return {"run_error": INVALID}, 3
    root = Path(root).absolute()
    rec = found[0]
    record = _summary(rec)
    entry, reason, code = _inspect(root, rec)
    if len(found) != 1:
        entry, reason, code = None, "Ambiguous record. Use a single numeric ID", 2
    if entry:
        record["name"] = entry["name"]
    out = dict(record=record, exec=dict(runnable=code == 0, entrypoint=entry, reason=reason),
               invoke_command=f"pocket.py invoke {record['idx']} --run" if record["idx"] else None,
               note=POLICY)
    if len(found) > 1:
        out["name_matches"] = [_summary(r) for r in found[:50]]
        out["match_count"] = len(found)
    try:
        run, timeout = _parse(rest)
    except (ValueError, TypeError, AttributeError):
        run, code, reason = True, 2, "Use --run and an optional --timeout from 0.001 to 300 seconds"
    if not run:
        return out, 0
    if not code:
        try:
            out["run"] = _run(root, entry, timeout)
            if out["run"]["termination"] == "OFFLINE_GUARD_OR_BOOTSTRAP_FAILED":
                reason, code = "Sandbox or bootstrap failed before verified completion", 4
                out["exec"].update(runnable=False, reason=reason)
            else:
                return out, out["run"]["exit_code"]
        except (OSError, subprocess.SubprocessError, ValueError, Refusal):
            reason, code = "Unable to start or clean up isolated entrypoint", 4
        except KeyboardInterrupt:
            reason, code = "Interrupted", 130
    out["run_refusal"] = dict(refused=True, reason=reason, invoke_status=record["invoke_status"],
                              blocker=reason, entrypoint_types=[entry["type"]] if entry else [])
    out["run_error"] = reason
    return out, code
