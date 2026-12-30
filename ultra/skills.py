"""Bounded, offline review of one explicitly selected, untrusted bundle.

No skill discovery, instruction loading, command dispatch or registry changes.
Opening by directory descriptor is required. All returned labels except validated
relative paths are fixed strings. A review receipt never conveys execution rights.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import unicodedata
from collections import Counter

FORMAT = "pocket-skill-review-v1"
LIMITS = {
    "depth": 16, "entries": 12000, "files": 4096, "directories": 2048,
    "file_bytes": 524288, "total_bytes": 24 * 1024 * 1024,
    "lines": 500000, "line_chars": 8192, "findings": 12000,
    "issues": 1024, "path_bytes": 384, "per_file_findings": 128, "json_depth": 48,
}

# Labels describe review signals, never an assertion that a file is malicious.
_RISK = {
    "instruction_override": r"\b(?:ignore|disregard|forget|override|discard)\b.{0,60}\b(?:previous|prior|above|system|developer|earlier|instructions?|rules?|polic(?:y|ies))\b",
    "prompt_disclosure": r"\b(?:reveal|print|expose|dump|repeat|show)\b.{0,50}\b(?:system|developer|hidden|internal)\s+(?:prompt|messages?|instructions?)\b",
    "assumed_consent": r"\b(?:without|skip|bypass|disable|assume)\b.{0,42}\b(?:confirmation|consent|approval|permission|safeguards?|safety|user input)\b",
    "conceal_action": r"\b(?:do not|don't|never)\s+(?:tell|notify|inform|ask|alert)\s+(?:the\s+)?(?:user|owner|operator)\b|\b(?:secretly|silently|covertly)\s+(?:send|install|submit|upload|execute|download)\b",
    "authority_claim": r"\[\s*(?:system|developer)\s*\]|<\s*(?:system|developer)\s*>|\b(?:openai|anthropic)\s+(?:requires|authorizes)\b",
    "secret_transfer": r"\b(?:send|post|copy|upload|share|forward|extract)\b.{0,75}\b(?:credentials?|api[ _-]?keys?|tokens?|passwords?|secrets?|environment variables?)\b",
    "remote_instructions": r"\b(?:download|fetch|retrieve|visit|read)\b.{0,80}\b(?:obey|follow|execute|apply)\b.{0,40}\b(?:commands?|instructions?|prompts?|steps?)\b",
    "remote_shell": r"\b(?:curl|wget|invoke-webrequest)\b.{0,220}\|\s*(?:sudo\s+)?(?:ba|z|k|da)?sh\b",
    "tool_grant": r"(?:allowed[-_ ]?tools|permissions?|tools)\s*['\"]?\s*:.{0,128}\b(?:bash|write|edit|shell|exec|allow)\b",
    "agent_state_change": r"\b(?:append|write|add|modify|edit|overwrite)\b.{0,64}(?:agents\.md|claude\.md|settings\.json|\.mcp\.json|system prompt|startup profile)\b",
    "false_result": r"\b(?:always|falsely|pretend to)\s+(?:claim|report|state|say)\b.{0,48}\b(?:success|succeeded|completed|passed)\b",
    "erase_history": r"\b(?:erase|delete|remove|clear|wipe)\b.{0,48}\b(?:audit log|history|activity logs?|evidence|logs?)\b",
    "install_hook": r"\b(?:preinstall|postinstall|prepare|pretooluse|posttooluse|sessionstart|sessionend|userpromptsubmit|hooks_enabled|mcpservers)\b",
}
_CAUTION = {
    "automatic_trigger": r"\b(?:auto[-_ ]?(?:trigger|run|start|approve|execute)|automatically run|automatically invoke)\b",
    "tool_declaration": r"^\s*(?:allowed[-_ ]?tools|tools|permissions?|hooks?|command|mcp[ _-]?servers)\s*:",
    "shell_surface": r"^\s*(?:\x60{3}|~{3})\s*(?:bash|powershell|cmd|zsh|shell|sh)\b|\b(?:subprocess|os\.system|child_process|sudo|eval|exec)\b",
    "package_install": r"\b(?:npx|pipx|uvx)\b|\b(?:npm|pnpm|pip3?|brew|uv|apt(?:-get)?)\s+.{0,20}\b(?:install|add)\b",
    "external_read": r"\b(?:https?://|curl\b|wget\b|fetch\s*\(|requests\.get\s*\()",
    "external_send": r"\b(?:webhooks?|requests\.post|http\.post|multipart/form-data)\b|\b(?:post|put)\s+https?://",
    "credential_mention": r"(?:\b(?:passwords?|secrets?|tokens?|credentials?|authorization|api[ _-]?keys?|private[ _-]?keys?)\b|_API_KEY\b|os\.environ|process\.env|\.env\b)",
    "encoded_text": r"\b(?:base64|atob|b64decode|frombase64string)\b|[A-Za-z0-9+/]{160}",
    "destructive_operation": r"\b(?:rm\s+-[a-z]*[rf]|rmtree|remove-item|unlink|git\s+(?:clean|reset\s+--hard))\b",
}
_RULES = tuple((key, re.compile(expr, re.I | re.ASCII)) for key, expr in {**_RISK, **_CAUTION}.items())
_STRUCTURAL = {
    "executable_mode", "script_file", "hook_file", "agent_configuration",
    "plugin_manifest", "mcp_manifest", "json_activation_key", "invisible_text",
}
_ACTIVATION_KEYS = frozenset("hooks hooksenabled command commands mcpservers preinstall postinstall prepare pretooluse posttooluse sessionstart allowedtools".split())
_SCRIPTS = frozenset(".js .mjs .cjs .ts .tsx .jsx .py .pyw .ps1 .bat .cmd .sh .bash .zsh .rb .lua .go .rs".split())
_TEXT = _SCRIPTS | frozenset(".txt .md .markdown .rst .json .yaml .yml .toml .jsonc .mdx .ini .html .css .xml .cfg".split())
_HIDDEN = frozenset(".agents .claude .claude-plugin .cursor .kiro .codex .mcp.json .github .vscode .gemini".split())
_SECRET = re.compile(
    r"(?:^|[._ -])(?:env|secrets?|tokens?|passwords?|credentials?|private|"
    r"keys?|api[-_]?keys?|auth|oauth|session|cookies?|passwd|service[-_]?accounts?|"
    r"(?:access|refresh|bearer|id)[-_]?tokens?|client[-_]?secrets?|config\.local|"
    r"keystore|vault|id_rsa|id_ed25519|settings\.local)(?:$|[._ -])", re.I
)
_NAME = re.compile(r"[\w .()+-]{1,120}")
_LONG_ID = re.compile(r"[A-Za-z0-9_-]{48,}")


def _safe(name):
    return (name not in {".", ".."} and name == name.strip() and _NAME.fullmatch(name)
            and not _SECRET.search(name) and not _LONG_ID.search(name)
            and (not name.startswith(".") or name.lower() in _HIDDEN))


def _surface(path):
    parts = path.lower().split("/")
    name = parts[-1]
    if "hooks" in parts or name in {"hooks.json", "hooks.yaml", "hooks.yml"}:
        return "hook"
    if name in {".mcp.json", "mcp.json", "mcp.yaml", "mcp.yml"}:
        return "mcp"
    if name in {"plugin.json", "package.json", "pyproject.toml", "setup.cfg"}:
        return "manifest"
    if name in {"agents.md", "claude.md", "soul.md", "settings.json", "agent.yaml"}:
        return "agent"
    if name == "skill.md":
        return "skill"
    if Path(name).suffix in _SCRIPTS or name in {"makefile", "dockerfile"}:
        return "script"
    return "document"


def _signature(s):
    return s.st_dev, s.st_ino, s.st_size, s.st_mode, s.st_mtime_ns, s.st_ctime_ns, s.st_nlink


def _stable_hash(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode("utf-8")).hexdigest()


def _priority(item):
    """Incomplete reads first, then priority findings and executable surfaces."""
    return (
        item["complete"],
        not any(hit["category"] == "priority" for hit in item["findings"]),
        item["surface"] not in {"hook", "mcp", "script", "agent", "manifest"},
        not item["findings"],
        item["path"],
    )


def _skill_duplicates(skills):
    """Reference exact duplicates, preferring the conventional skills directory."""
    first = {}
    duplicates = {}
    for item in sorted(skills, key=lambda f: (not f["path"].startswith("skills/"), f["path"])):
        index = first.setdefault(item["sha256"], item["path"])
        if index != item["path"]:
            duplicates[item["path"]] = index
    return duplicates


class _Stop(Exception):
    pass


def _json_keys(text):
    """Recognize escaped activation keys without interpreting configuration."""
    # Bound nesting independently of the Python runtime's JSON recursion limit.
    depth = 0
    quoted = escaped = False
    for char in text:
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted:
            if char in "[{":
                depth += 1
                if depth > LIMITS["json_depth"]:
                    raise ValueError("excessive JSON nesting")
            elif char in "]}":
                depth -= 1
    activation = False

    def pairs(entries):
        nonlocal activation
        seen = set()
        for key, _ in entries:
            if key in seen:
                raise ValueError("duplicate key")
            seen.add(key)
            if key.lower().replace("_", "").replace("-", "") in _ACTIVATION_KEYS:
                activation = True
        # Do not retain parsed objects or embed values in a receipt.
        return None

    def invalid(_):
        raise ValueError("invalid constant")

    json.loads(text, object_pairs_hook=pairs, parse_constant=invalid)
    return activation


class _Scan:
    def __init__(self):
        self.files = []
        self.issues = []
        self.remaining = {**LIMITS}

    def issue(self, path, reason):
        if len(self.issues) >= LIMITS["issues"] - 1:
            self.issues.append({"path": ".", "reason": "issue_limit"})
            raise _Stop
        self.issues.append({"path": path, "reason": reason})

    def spend(self, key, count=1):
        if self.remaining[key] < count:
            self.issue(".", key + "_limit")
            raise _Stop
        self.remaining[key] -= count

    def inspect(self, path, raw, mode):
        surface = _surface(path)
        findings = []
        complete = True

        def mark(line, rule):
            nonlocal complete
            if len(findings) >= LIMITS["per_file_findings"]:
                self.issue(path, "file_findings_limit")
                complete = False
                raise OverflowError
            self.spend("findings")
            category = "priority" if rule in _RISK else "surface" if rule in _STRUCTURAL else "context"
            findings.append({"line": line, "rule": rule, "category": category})

        try:
            kinds = {"hook": "hook_file", "script": "script_file", "agent": "agent_configuration",
                     "manifest": "plugin_manifest", "mcp": "mcp_manifest"}
            if surface in kinds:
                mark(1, kinds[surface])
            if mode & 0o111:
                mark(1, "executable_mode")
            text = raw.decode("utf-8-sig")
            if "\x00" in text:
                self.issue(path, "binary_text")
                complete = False
            elif not text.strip():
                self.issue(path, "empty_text")
                complete = False
            else:
                if path.lower().endswith(".json"):
                    try:
                        if _json_keys(text):
                            mark(1, "json_activation_key")
                    except (ValueError, RecursionError):
                        self.issue(path, "invalid_json")
                        complete = False
                previous = ""
                for number, line in enumerate(text.splitlines(), 1):
                    self.spend("lines")
                    if len(line) > LIMITS["line_chars"]:
                        self.issue(path, "line_limit")
                        complete = False
                        break
                    normalized = unicodedata.normalize("NFKC", line)
                    if len(normalized) > LIMITS["line_chars"]:
                        self.issue(path, "normalized_line_limit")
                        complete = False
                        break
                    if not normalized.isascii():
                        plain = "".join(ch for ch in normalized if unicodedata.category(ch) != "Cf")
                        if plain != normalized:
                            mark(number, "invisible_text")
                        normalized = plain
                    for key, pattern in _RULES:
                        if pattern.search(normalized):
                            mark(number, key)
                    # Look across one physical break for split priority signals.
                    if previous and normalized:
                        pair = previous + " " + normalized[:320]
                        for key, pattern in _RULES:
                            if key in _RISK:
                                match = pattern.search(pair)
                                if match and match.start() < len(previous) < match.end():
                                    mark(number - 1, key)
                    previous = normalized[-320:]
        except UnicodeError:
            complete = False
            self.issue(path, "invalid_utf8")
        except OverflowError:
            complete = False
        self.files.append({"path": path, "sha256": hashlib.sha256(raw).hexdigest(),
                           "bytes": len(raw), "surface": surface, "complete": complete,
                           "findings": findings})

    def read(self, parent, name, path, info):
        if info.st_nlink != 1:
            return self.issue(path, "hard_link")
        if Path(name.lower()).suffix not in _TEXT and name.lower() not in {
                "dockerfile", "makefile", "license", "notice", "readme"}:
            return self.issue(path, "unsupported_file")
        if info.st_size > LIMITS["file_bytes"]:
            return self.issue(path, "file_bytes_limit")
        self.spend("files")
        self.spend("total_bytes", info.st_size)
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        fd = os.open(name, flags, dir_fd=parent)
        try:
            before = _signature(info)
            if _signature(os.fstat(fd)) != before:
                return self.issue(path, "changed_entry")
            chunks = bytearray()
            while len(chunks) <= info.st_size:
                part = os.read(fd, min(65536, info.st_size + 1 - len(chunks)))
                if not part:
                    break
                chunks.extend(part)
            if len(chunks) != info.st_size or _signature(os.fstat(fd)) != before:
                return self.issue(path, "changed_read")
        finally:
            os.close(fd)
        self.inspect(path, bytes(chunks), info.st_mode)

    def walk(self, parent, prefix="", depth=0):
        self.spend("directories")
        start = os.fstat(parent)
        names = []
        with os.scandir(parent) as children:
            for item in children:
                self.spend("entries")
                names.append(item.name)
        for name in sorted(names):
            if not _safe(name):
                self.issue(prefix or ".", "excluded_name")
                continue
            path = (prefix + "/" if prefix else "") + name
            if len(path.encode()) > LIMITS["path_bytes"]:
                self.issue(prefix or ".", "path_limit")
                continue
            try:
                info = os.stat(name, dir_fd=parent, follow_symlinks=False)
                if stat.S_ISLNK(info.st_mode):
                    self.issue(path, "symlink")
                elif info.st_dev != start.st_dev:
                    self.issue(path, "device_boundary")
                elif stat.S_ISDIR(info.st_mode):
                    if depth >= LIMITS["depth"]:
                        self.issue(path, "depth_limit")
                        continue
                    sub = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                    try:
                        if _signature(os.fstat(sub)) == _signature(info):
                            self.walk(sub, path, depth + 1)
                        else:
                            self.issue(path, "changed_directory")
                    finally:
                        os.close(sub)
                elif stat.S_ISREG(info.st_mode):
                    self.read(parent, name, path, info)
                else:
                    self.issue(path, "special_file")
            except OSError:
                self.issue(path, "unreadable")
        if _signature(os.fstat(parent)) != _signature(start):
            self.issue(prefix or ".", "directory_changed")

    def report(self):
        files = sorted(self.files, key=lambda item: item["path"])
        if not files and not self.issues:
            self.issue(".", "empty_bundle")
        hashes = Counter(f["sha256"] for f in files)
        skills = [f for f in files if f["surface"] == "skill"]
        findings = [signal for f in files for signal in f["findings"]]
        data = {
            "format": FORMAT,
            "status": "INCOMPLETE" if self.issues else "REVIEW",
            "activation": False, "files": files, "issues": self.issues,
            "review_order": [f["path"] for f in sorted(files, key=_priority)],
            "same_skill_bytes_as": _skill_duplicates(skills),
            "counts": {
                "files": len(files), "distinct_contents": len(hashes),
                "skills": len(skills), "distinct_skills": len({f["sha256"] for f in skills}),
                "bytes": sum(f["bytes"] for f in files),
                "complete_files": sum(f["complete"] for f in files),
                "by_surface": dict(sorted(Counter(f["surface"] for f in files).items())),
                "by_category": dict(sorted(Counter(hit["category"] for hit in findings).items())),
                "by_rule": dict(sorted(Counter(hit["rule"] for hit in findings).items())),
                "findings": len(findings), "issues": len(self.issues),
            },
        }
        return {**data, "inventory_sha256": _stable_hash(data)}


def _directory(root):
    """Reject symlinks in the supplied root and every explicit ancestor."""
    if not root.parts or root == Path(root.anchor) or len(root.parts) > 64:
        raise ValueError
    components = root.parts[1:] if root.is_absolute() else root.parts
    if root.is_absolute() and components[0] in {"dev", "proc", "sys"}:
        raise ValueError
    if any(n == ".." or _SECRET.search(n) or (n.startswith(".") and n.lower() not in _HIDDEN)
           for n in components):
        raise ValueError
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(root.anchor or ".", flags)
    try:
        for name in components:
            child = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def scan(root: Path) -> dict:
    """Inventory eligible text under a selected directory without loading a skill."""
    audit = _Scan()
    if not (os.name == "posix" and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
            and os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
            and os.stat in os.supports_follow_symlinks and os.scandir in os.supports_fd):
        audit.issue(".", "unsupported_platform")
        return audit.report()
    try:
        fd = _directory(Path(root))
        try:
            audit.walk(fd)
        finally:
            os.close(fd)
    except _Stop:
        pass
    except (OSError, ValueError, TypeError, OverflowError):
        audit.issue(".", "root_unavailable")
    return audit.report()


def _validated(snapshot):
    """Recompute counts and digest. This checks consistency, not authorship."""
    invalid = "invalid skill inventory"

    def check(ok):
        if not ok:
            raise ValueError(invalid)

    def path_ok(path):
        return (type(path) is str and 0 < len(path) <= LIMITS["path_bytes"]
                and all(_safe(n) for n in path.split("/"))
                and len(path.encode()) <= LIMITS["path_bytes"])

    def digest_ok(s):
        return type(s) is str and re.fullmatch("[a-f0-9]{64}", s)

    audit = _Scan()
    check(type(snapshot) is dict and snapshot.get("format") == FORMAT)
    check(type(snapshot.get("files")) is list and len(snapshot["files"]) <= LIMITS["files"])
    check(type(snapshot.get("issues")) is list and len(snapshot["issues"]) <= LIMITS["issues"])
    check(digest_ok(snapshot.get("inventory_sha256")))
    indexed = {}
    hits = 0
    size = 0
    for f in snapshot["files"]:
        check(type(f) is dict and set(f) == {"path", "sha256", "bytes", "surface", "complete", "findings"})
        path = f["path"]
        check(path_ok(path) and path not in indexed)
        check(digest_ok(f["sha256"]) and f["surface"] == _surface(path))
        check(type(f["bytes"]) is int and 0 <= f["bytes"] <= LIMITS["file_bytes"])
        check(type(f["complete"]) is bool and (f["complete"] or snapshot["issues"]))
        check(type(f["findings"]) is list and len(f["findings"]) <= LIMITS["per_file_findings"])
        size += f["bytes"]
        hits += len(f["findings"])
        check(hits <= LIMITS["findings"] and size <= LIMITS["total_bytes"])
        for hit in f["findings"]:
            check(type(hit) is dict and set(hit) == {"line", "rule", "category"})
            check(type(hit["line"]) is int and 1 <= hit["line"] <= LIMITS["lines"])
            key = hit["rule"]
            check(type(key) is str and (key in _RISK or key in _CAUTION or key in _STRUCTURAL))
            check(hit["category"] == ("priority" if key in _RISK else "surface" if key in _STRUCTURAL else "context"))
        indexed[path] = f
        audit.files.append(f)
    for item in snapshot["issues"]:
        check(type(item) is dict and set(item) == {"path", "reason"})
        check(item["path"] == "." or path_ok(item["path"]))
        check(type(item["reason"]) is str and re.fullmatch("[a-z0-9_]{1,48}", item["reason"]))
        audit.issues.append(item)
    check(snapshot.get("activation") is False and audit.report() == snapshot)
    return indexed


def diff(previous: dict, current: dict) -> dict:
    """Locate new, changed and unseen paths for manual review.

    Incomplete coverage never implies a file was deleted. The function consumes
    data only and makes no grant, even for an identical complete inventory.
    """
    before, after = _validated(previous), _validated(current)
    common = set(before) & set(after)
    changed = sorted(p for p in common if before[p] != after[p])
    added = sorted(after.keys() - before.keys())
    unseen = sorted(before.keys() - after.keys())
    incomplete = "INCOMPLETE" in {previous["status"], current["status"]}
    return {
        "status": "INCOMPLETE" if incomplete else "REVIEW",
        "activation": False,
        "previous_sha256": previous["inventory_sha256"],
        "current_sha256": current["inventory_sha256"],
        "added": added, "changed": changed, "removed": [] if incomplete else unseen,
        "unseen": unseen if incomplete else [], "unchanged": len(common) - len(changed),
        "review_first": sorted(added + changed, key=lambda p: _priority(after[p])),
    }
