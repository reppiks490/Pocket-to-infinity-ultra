"""Run an already reviewed local smoke. This module never activates an artifact.

The trusted operator owns the registry and activated tree. The per-process
socket policy is defense in depth, not a sandbox for unreviewed code.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
import tempfile
import time


_STATUSES = ("invocable_now", "invocable_now_activated_venv")
_TYPES = {"activated_venv", "python_venv"}
_DENIED = re.compile(r"evilginx|mlfinlab|\bhard[ _-]block\b", re.I)
_PYTHON = re.compile(r"python(?:3(?:\.[0-9]+)?)?")
_SECRET = re.compile(
    r"\b(?:bearer\s+\S+|(?:password|credential|authorization|token|secret|api[_ -]?key)"
    r"""[\s'"]*[:=]\s*\S+|(?:sk-|gh[pousr]_|github_pat_)[\w-]{12,}|AKIA[A-Z0-9]{16})"""
    r"|-----BEGIN [A-Z ]*PRIVATE KEY|https?://[^/\s]+@[^/\s]+", re.I)
_OUTPUT_LIMIT = 1024 * 1024
_RESTRICTED_ARG = re.compile(
    r"^(?:-{0,2})(?:api[-_]?key|password|passphrase|authorization|credential[s]?|secret|token|"
    r"(?:run[-_])?live(?:[-_]trad(?:ing|e))?|(?:place[-_])?orders?|buy|sell|trade)(?:[=:\s]|$)", re.I)


def runnable_status(rec):
    """Check the exact two activated status labels and permanent exclusions."""
    return (
        rec.get("invoke_status") in _STATUSES
        and str(rec.get("idx")) not in {"7879", "7887"}
        and not any(_DENIED.search(str(rec.get(k, ""))) for k in
                    ("name", "installed_path", "blocker"))
    )


def _require(valid, message):
    if not valid:
        raise ValueError(message)


def _path(value, root):
    _require(isinstance(value, str) and 0 < len(value) <= 4096
             and not any(ord(c) < 32 for c in value), "invalid activation path")
    path = Path(value)
    _require(".." not in path.parts, "parent path in activation")
    if not path.is_absolute():
        path = root.parent / path if path.parts[:1] == (root.name,) else root / path
    _require(path.is_relative_to(root), "entrypoint outside activated directory")
    return path


def _digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(131072), b""):
            h.update(chunk)
    return h.hexdigest()


def _file(path, maximum):
    _require(not path.is_symlink() and path.is_file() and path.resolve(strict=True) == path
             and path.stat().st_size <= maximum, "invalid activation file")
    return _digest(path)


def _interpreter(py):
    """Venv Python may link to an installed interpreter or be its exact copy."""
    _require(_PYTHON.fullmatch(py.name) and py.is_file() and os.access(py, os.X_OK),
             "missing or invalid venv interpreter")
    resolved = py.resolve(strict=True)
    system = {Path(sys.executable).resolve(strict=True)}
    for folder in {Path("/usr/bin"), Path("/usr/local/bin"), Path(sys.base_prefix) / "bin"}:
        for path in folder.glob("python3*"):
            if _PYTHON.fullmatch(path.name) and path.is_file():
                system.add(path.resolve(strict=True))
    if resolved not in system:
        # A copied interpreter must live in this venv and match an installed Python.
        _require(resolved.parent == py.parent and resolved.stat().st_size <= 64 << 20,
                 "venv interpreter link does not target system Python")
        digest = _digest(resolved)
        _require(any(p.stat().st_size == resolved.stat().st_size and _digest(p) == digest
                     for p in system), "unknown copied interpreter")


class _Activation(dict):
    """Public descriptor with process-local origin for revalidation."""
    __slots__ = ("root", "entry")


def _validate(entry, root):
    _require(root.resolve(strict=True) == root and root.is_dir(),
             "activation root missing or symlinked")
    py = _path(entry.get("python") or entry.get("venv_python"), root)
    smoke = _path(entry.get("smoke") or entry.get("script"), root)
    folder = smoke.parent
    _require(folder.parent == root and smoke.name == "smoke.py" and
             py.parent.name == "bin" and py.parent.parent.name in {"venv", ".venv"}
             and py.parent.parent.parent == folder, "expected smoke and venv in one activation")
    _require(folder.resolve(strict=True) == folder and py.parent.resolve(strict=True) == py.parent,
             "symlinked activation directory")
    _require(not any(_DENIED.search(str(s)) for s in
                     (folder.name, entry.get("name"), entry.get("package"))),
             "activation excluded by policy")
    wave = re.sub(r"[-_ ]", "", str(entry.get("wave") or "")).upper()
    _require(wave in {"", "U1", "WAVEU1", "ULTRAU1", "1", "W1", "WAVE1"},
             "wave requires separate review")
    _interpreter(py)
    files = {"smoke": smoke, "venv_config": py.parent.parent / "pyvenv.cfg"}
    if entry.get("lockfile") is not None:
        lock = _path(entry["lockfile"], root)
        _require(lock.parent == folder, "lockfile outside activation")
        files["lockfile"] = lock
    hashes = {label + "_sha256": _file(p, 4 << 20) for label, p in files.items()}
    for key in ("smoke_sha256", "lockfile_sha256"):
        if key in entry:
            _require(hashes.get(key) == entry[key] and key in hashes, "activation checksum mismatch")
    # Never use an external HOME, cache directory or TMPDIR supplied by a row.
    home = _path(entry.get("home") or str(folder / "home"), root)
    _require(home.parent == folder and not home.is_symlink() and not (folder / "tmp").is_symlink(),
             "invalid activation home or temp directory")
    act = _Activation(name=entry.get("name") or entry.get("package") or folder.name,
                      python=str(py), smoke=str(smoke), dir=str(folder), home=str(home),
                      type=entry["type"], wave=entry.get("wave"), package=entry.get("package"),
                      pinned=entry.get("pinned"), **hashes)
    act.root, act.entry = root, entry
    return act


def venv_entrypoint(rec, activated):
    """Select one enabled Wave 1 or U1 smoke. Never expose the raw registry data."""
    if not runnable_status(rec):
        return None
    try:
        raw = rec.get("entrypoint") or "[]"
        if not isinstance(raw, str) or len(raw) > 262144:
            return {"broken": "invalid or oversized activation metadata"}
        items = json.loads(raw)
        if isinstance(items, dict):
            items = [items]
        if not isinstance(items, list):
            return None
        choices = [e for e in items if isinstance(e, dict) and e.get("type") in _TYPES]
        if not choices:
            return None
        if len(choices) != 1:
            return {"broken": "ambiguous venv entrypoints"}
        return _validate(choices[0], Path(activated).absolute())
    except (OSError, RuntimeError, ValueError, TypeError, OverflowError):
        return {"broken": "invalid, missing, excluded or changed activation files"}


# Executed with the host interpreter in isolated, no-site mode. No venv code
# (including .pth files) executes until the kernel filter is active. Deny
# network sockets and io_uring setup. Local socketpair for asyncio still works.
_GUARD = """
import ctypes as c, errno, os, sys
status_fd = int(sys.argv.pop(1))
os.set_inheritable(status_fd, False)
try:
    lib = c.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [c.c_uint32]
    lib.seccomp_init.restype = c.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes = [c.c_char_p]
    lib.seccomp_rule_add.argtypes = [c.c_void_p, c.c_uint32, c.c_int, c.c_uint]
    lib.seccomp_load.argtypes = [c.c_void_p]
    ctx = lib.seccomp_init(0x7fff0000)
    if not ctx:
        raise RuntimeError
    for name in (b"socket", b"connect", b"bind", b"listen", b"accept", b"accept4", b"io_uring_setup"):
        number = lib.seccomp_syscall_resolve_name(name)
        if number == -1 or lib.seccomp_rule_add(ctx, 0x50000 | errno.EPERM, number, 0):
            raise RuntimeError
    if lib.seccomp_load(ctx):
        raise RuntimeError
except Exception:
    os.write(status_fd, b"guard")
    sys.exit(4)
try:
    os.execv(sys.argv[1], sys.argv[1:])
except OSError:
    os.write(status_fd, b"interpreter")
    sys.exit(4)
"""


def _kill_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _capture(proc, timeout):
    """Drain both pipes without retaining the full stream or waiting forever."""
    deadline = time.monotonic() + timeout
    tails = {"stdout": b"", "stderr": b""}
    sizes = {"stdout": 0, "stderr": 0}
    status = None
    expired = False
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(proc.stdout, selectors.EVENT_READ, "stdout")
            selector.register(proc.stderr, selectors.EVENT_READ, "stderr")
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    status = 124
                    expired = True
                    break
                for key, _ in selector.select(remaining):
                    data = os.read(key.fd, 16384)
                    if not data:
                        selector.unregister(key.fileobj)
                        continue
                    stream = key.data
                    sizes[stream] += len(data)
                    tails[stream] = (tails[stream] + data)[-8192:]
                if sum(sizes.values()) > _OUTPUT_LIMIT:
                    status = 4
                    break
            if status is None:
                try:
                    status = proc.wait(timeout=max(0, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    status = 124
                    expired = True
    finally:
        _kill_group(proc)
        proc.stdout.close()
        proc.stderr.close()
        proc.wait(timeout=3)
    out = {"exit_code": status, "attempted": True, "timed_out": expired,
           "output_limit_exceeded": sum(sizes.values()) > _OUTPUT_LIMIT}
    for k, n in (("stdout", 4000), ("stderr", 2000)):
        decoded = tails[k].decode("utf-8", errors="replace")
        out[k] = "[sensitive output withheld]" if _SECRET.search(decoded) else decoded[-n:]
        out[k + "_bytes"] = sizes[k]
    return out


def _refused(reason, code=4):
    return {"exit_code": code, "attempted": False, "timed_out": False,
            "reason": reason, "stdout": "", "stderr": ""}


def run_venv_entrypoint(act, extra_args, timeout):
    """Execute exactly one smoke, without a shell or inherited credentials."""
    if (type(timeout) not in (int, float) or not 0 < timeout <= 3600
            or not isinstance(extra_args, (list, tuple)) or len(extra_args) > 64
            or any(not isinstance(arg, str) or len(arg) > 1024 or "\0" in arg
                   or _SECRET.search(arg) or _RESTRICTED_ARG.match(arg) for arg in extra_args)):
        return _refused("Invalid timeout or smoke arguments", 3)
    if not isinstance(act, _Activation) or sys.platform != "linux":
        return _refused("Requires a validated Linux venv and libseccomp.so.2")
    start = time.monotonic()
    dispatched = False
    try:
        if _validate(act.entry, act.root) != act:
            return _refused("Activation changed since validation")
        with tempfile.TemporaryDirectory(dir=act["dir"], prefix=".smoke-") as work:
            home, tmp = Path(work) / "home", Path(work) / "tmp"
            home.mkdir(mode=0o700)
            tmp.mkdir(mode=0o700)
            env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(home),
                   "LANG": "C.UTF-8", "TMPDIR": str(tmp),
                   "XDG_CACHE_HOME": str(home / ".cache"),
                   "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
            cmd = [act["python"], "-I", "-B", act["smoke"]]
            # The guard's private descriptor closes on exec. A smoke cannot
            # impersonate a pre-dispatch refusal through stderr or exit code.
            with tempfile.TemporaryFile(dir=work) as status:
                proc = subprocess.Popen(
                    [sys.executable, "-I", "-B", "-S", "-c", _GUARD, str(status.fileno()),
                     *cmd, *extra_args], pass_fds=(status.fileno(),),
                    cwd=act["dir"], env=env, stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
                dispatched = True
                result = _capture(proc, timeout)
                status.seek(0)
                failure = status.read()
                if failure:
                    return _refused("Linux socket isolation unavailable" if failure == b"guard"
                                    else "Venv interpreter unavailable")
            result.update(timeout_seconds=timeout, duration_seconds=round(time.monotonic() - start, 3),
                          command=cmd, argument_count=len(extra_args), cwd=act["dir"],
                          env_keys=sorted(env), home=str(home), tmpdir=str(tmp),
                          smoke_sha256=act["smoke_sha256"])
            return result
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        refusal = _refused("Activation unavailable or changed. Inspect the smoke before retrying.")
        refusal["attempted"] = dispatched
        return refusal
