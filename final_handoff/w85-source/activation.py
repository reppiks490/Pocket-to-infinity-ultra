"""Inspect existing Wave 1/U1 smoke records without executing registry-supplied commands."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import subprocess
import time

ACTIVE = {"invocable_now", "invocable_now_activated_venv"}
HOST = {"invocable_now_muse_native_or_connected", "public_api_no_key"}
DENIED = {"evilginx2", "mlfinlab"}
LIMIT = 1 << 20


ENTRYPOINT_BYTES = 1024 * 1024
ENTRYPOINT_NODES = 4096
ENTRYPOINT_DEPTH = 64


def strict_entrypoints(text):
    """Return object entries, or None for malformed nonempty metadata."""
    if text is None or text == "":
        return []
    if not isinstance(text, str):
        return None
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate entrypoint key")
        return obj
    try:
        if len(text) > ENTRYPOINT_BYTES or len(text.encode("utf-8")) > ENTRYPOINT_BYTES:
            return None
        ep = json.loads(text, object_pairs_hook=unique)
        # Bound traversal before any inspection and refuse non-scalar strings.
        # JSON escapes can introduce unpaired surrogates despite valid input bytes.
        stack = [(ep, 0)]
        seen = 0
        while stack:
            value, depth = stack.pop()
            seen += 1
            if seen > ENTRYPOINT_NODES or depth > ENTRYPOINT_DEPTH:
                return None
            if isinstance(value, str):
                value.encode("utf-8")
            elif isinstance(value, dict):
                if len(value) * 2 + len(stack) + seen > ENTRYPOINT_NODES:
                    return None
                for k, v in value.items():
                    stack.extend(((k, depth + 1), (v, depth + 1)))
            elif isinstance(value, list):
                if len(value) + len(stack) + seen > ENTRYPOINT_NODES:
                    return None
                stack.extend((v, depth + 1) for v in value)
        json.dumps(ep, allow_nan=False)
    except (ValueError, TypeError, RecursionError):
        return None
    if isinstance(ep, dict):
        return [ep]
    if isinstance(ep, list) and all(isinstance(item, dict) for item in ep):
        return ep
    return None


def parse_entrypoints(rec):
    return strict_entrypoints(rec.get("entrypoint")) or []


def entrypoint_admitted(status, text):
    # Empty means no smoke declaration, not a verified runnable entrypoint.
    return int(status not in ACTIVE or strict_entrypoints(text) is not None)


def blocked(rec):
    fields = [str(rec.get(k, "")).lower() for k in ("name", "installed_path", "entrypoint")]
    return rec.get("idx") in (7879, 7887) or any(word in s for s in fields for word in DENIED)


def category(rec):
    status = rec.get("invoke_status") or ""
    if blocked(rec):
        return "policy_blocked"
    if status in ACTIVE:
        return "declared_active"
    if status in HOST:
        return "host_or_public"
    if "quarantin" in status:
        return "quarantined"
    if "metadata" in status or "snapshot" in status:
        return "metadata_only"
    if "connect" in status or "key" in status:
        return "blocked_on_connect"
    return "other_or_unknown"


def inspect(rec, base):
    """Only accept a matching pair of smoke script and Python interpreter from one activation."""
    candidates = [e for e in parse_entrypoints(rec) if isinstance(e, dict)
                  and e.get("type") in ("activated_venv", "python_venv")]
    if not candidates:
        return None
    broken = {"broken": "Missing, ambiguous or unsafe venv entrypoint. Review the activation on this machine."}
    if len(candidates) != 1 or not base.is_dir() or base.is_symlink():
        return broken
    e = candidates[0]
    try:
        def path(raw):
            if not isinstance(raw, str) or not raw or "\0" in raw or ".." in Path(raw).parts:
                raise ValueError()
            p = Path(raw)
            # Relative paths are always relative to the Pocket root, never the caller.
            return p if p.is_absolute() else base.parent / p
        py = path(e.get("python") or e.get("venv_python"))
        smoke = path(e.get("smoke") or e.get("script"))
        act = smoke.parent
        if (act.parent != base or not re.fullmatch(r"[A-Za-z0-9_.-]{1,96}", act.name)
                or smoke.name != "smoke.py" or not smoke.is_file()
                or smoke.resolve(strict=True) != smoke or not py.is_file()
                or py.parent.parent.parent != act or py.parent.name != "bin"
                or py.parent.parent.name not in ("venv", ".venv")
                or not re.fullmatch(r"python(?:3(?:\.\d+)?)?", py.name)
                or py.parent.resolve(strict=True) != py.parent or not os.access(py, os.X_OK)):
            return broken
        target = py.resolve(strict=True)
        if not re.fullmatch(r"python(?:3(?:\.\d+)?)?", target.name):
            return broken
        if target.parent not in (py.parent, Path("/usr/bin"), Path("/usr/local/bin"),
                                  Path(os.path.realpath(os.sys.executable)).parent):
            return broken
        config = py.parent.parent / "pyvenv.cfg"
        if not config.is_file() or config.is_symlink():
            return broken
        home, tmp = act / "home", act / "tmp"
        if e.get("home") and path(e["home"]) != home:
            return broken
        for d in (home, tmp, home / ".cache"):
            if d.is_symlink() or d.resolve() != d or (d.exists() and not d.is_dir()):
                return broken
        lock = e.get("lockfile")
        if lock:
            lock = path(lock)
            if lock.parent != act or not lock.is_file() or lock.is_symlink():
                return broken
        return {"name": act.name, "type": e["type"], "python": str(py), "smoke": str(smoke),
                "dir": str(act), "home": str(home)}
    except (RuntimeError, TypeError, ValueError, OSError):
        return broken


def refuse(rec, message):
    return {"refused": True, "reason": message, "blocker": rec.get("blocker"),
            "invoke_status": rec.get("invoke_status")}


def smoke_flags_valid(extra):
    return (isinstance(extra, (list, tuple)) and len(extra) <= 2
            and all(isinstance(s, str) and s in {"--help", "--version", "--verbose", "-v", "--quiet", "-q"}
                    for s in extra))


def smoke_timeout_valid(timeout):
    return type(timeout) in (int, float) and 0 < timeout <= 900


def smoke(act, timeout, extra):
    if not smoke_timeout_valid(timeout):
        raise ValueError("timeout")
    if not smoke_flags_valid(extra):
        return {"exit_code": 3, "refused": True, "reason": "Only reviewed smoke display flags are accepted."}
    unshare = shutil.which("unshare", path="/usr/bin:/bin")
    if not unshare:
        return {"exit_code": 4, "refused": True, "reason": "Network namespace isolation unavailable."}
    home, tmp = Path(act["home"]), Path(act["dir"]) / "tmp"
    for d in (home, tmp):
        d.mkdir(mode=0o700, exist_ok=True)
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(tmp),
           "XDG_CACHE_HOME": str(home / ".cache"), "LANG": "C.UTF-8",
           "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    # Refuse when Linux disables user namespaces. Never fall back to connected execution.
    isolation = [unshare, "--user", "--map-root-user", "--net"]
    try:
        ready = subprocess.run(isolation + ["/bin/true"], stdin=subprocess.DEVNULL, env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        ready = None
    if not ready or ready.returncode:
        return {"exit_code": 4, "refused": True, "reason": "Network namespace isolation unavailable."}
    start = time.monotonic()
    cmd = isolation + [act["python"], "-I", "-B", act["smoke"], *extra]
    size, reason = 0, None
    digests = {"stdout": hashlib.sha256(), "stderr": hashlib.sha256()}
    # Do not echo third-party output, which may include user or machine data.
    with subprocess.Popen(cmd, cwd=act["dir"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, start_new_session=True) as p, selectors.DefaultSelector() as sel:
        sel.register(p.stdout, selectors.EVENT_READ, "stdout")
        sel.register(p.stderr, selectors.EVENT_READ, "stderr")
        try:
            while sel.get_map() or p.poll() is None:
                left = timeout - (time.monotonic() - start)
                if left <= 0:
                    reason = "timeout"
                    break
                for key, _ in sel.select(min(left, .1)):
                    b = os.read(key.fd, 65536)
                    if not b:
                        sel.unregister(key.fd)
                        continue
                    size += len(b)
                    digests[key.data].update(b)
                if size > LIMIT:
                    reason = "output_limit"
                    break
        finally:
            # Includes children that inherited pipes or stayed alive after their parent.
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
    status = 124 if reason == "timeout" else 4 if reason else p.returncode
    return {"exit_code": status, "timed_out": reason == "timeout", "timeout_seconds": timeout,
            "duration_seconds": round(time.monotonic() - start, 4), "stop_reason": reason,
            "env_keys": sorted(env), "network_namespace": True, "captured_bytes": size,
            "output_sha256": {k: h.hexdigest() for k, h in digests.items()}}
