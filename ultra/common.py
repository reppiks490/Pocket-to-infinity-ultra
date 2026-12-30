"""Size-limited canonical JSON for the CLI, receipts and MCP."""
import hashlib
import json
import math
import os
import stat


class Refusal(ValueError):
    """Only use fixed messages or trusted constants. Never interpolate input."""


def require(ok, why="invalid input"):
    if not ok:
        raise Refusal(why)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def parse(data, limit=524288):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            require(k not in result, "duplicate object key")
            result[k] = v
        return result

    def check(x, depth=0):
        require(depth <= 32, "JSON nesting limit")
        if isinstance(x, dict):
            for y in x.values():
                check(y, depth+1)
        elif isinstance(x, list):
            for y in x:
                check(y, depth+1)
        elif isinstance(x, float):
            require(math.isfinite(x), "nonfinite input")

    try:
        if isinstance(data, str):
            data = data.encode()
        require(len(data) <= limit, "JSON input too large")
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
        check(obj)
        encode(obj)
        return obj
    except Refusal:
        raise
    except (ValueError, RecursionError, TypeError):
        raise Refusal("invalid JSON") from None


def bounded_file(path, limit):
    require(not path.is_symlink() and path.is_file(), "expected a regular local file")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size <= limit, "file limit")
        raw = f.read(limit+1)
    require(len(raw) <= limit, "file limit")
    return raw
