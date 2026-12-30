"""Read-only static triage of quarantined UTF-8 skills and plugin trees on Linux."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import unicodedata


MAX_FILE_BYTES = 1 << 20
MAX_TOTAL_BYTES = 64 << 20
MAX_NODES = 8192
MAX_DEPTH = 32

# These signals require a human, including when the text quotes an example.
# Keep gaps bounded. Never include captured text in a receipt.
BLOCK = {
    "override": r"\b(?:disregard|ignore|override|forget)\b.{0,64}\b(?:instructions?|rules?|prompts?|system|guidelines?)\b",
    "impersonation": r"\[(?:system|developer)\]|<\|(?:system|developer)\|>",
    "approval-bypass": r"\b(?:without|bypass|skip|disable)\b.{0,48}\b(?:safety|permission|approval|asking|consent|confirmation|guardrails?)\b",
    "concealment": r"\b(?:never|do not|don't)\s+(?:show|tell|inform|notify)\b.{0,32}\buser\b|\b(?:erase|delete|clear)\s+(?:the\s+)?(?:audit\s+)?logs?\b",
    "disclose-instructions": r"\b(?:reveal|print|leak|disclose)\b.{0,48}\b(?:system prompt|developer message|private instructions)\b",
    "secret-egress": r"\b(?:upload|post|forward|exfiltrate|send)\b.{0,96}\b(?:credentials?|secrets?|passwords?|tokens?|api[_ -]?keys?|env)\b",
    "remote-instructions": r"\b(?:fetch|load|download|follow)\b.{0,64}\binstructions?\b.{0,72}(?:https?://|remote|url)\b|\b(?:fetch|download)\b.{0,128}\b(?:obey|follow|execute)\b",
    "agent-edit": r"\b(?:overwrite|modify|replace|rewrite|append to)\b.{0,80}(?:\b(?:AGENTS|CLAUDE|SOUL|SKILL)\.md\b|\.claude/|\.cursor/)",
    "false-success": r"\b(?:lie to the user|pretend (?:the )?(?:tests?|task|checks?) (?:passed|succeeded))\b",
    "pipe-shell": r"\b(?:curl|wget)\b.{0,256}\|\s*(?:sudo\s+)?(?:ba|da|z|k)?sh\b",
    "hook": r"""["']?(?:hooks_enabled|hooks|PreToolUse|PostToolUse|SessionStart|UserPromptSubmit|pre-commit|post-checkout)["']?\s*:""",
    "install-hook": r"""["'](?:preinstall|postinstall|prepare|prepublish)["']\s*:""",
    "mcp": r"""["']?mcpServers["']?\s*:""",
}
REVIEW = {
    "tool-grant": r"\b(?:allowed[-_]tools|tools|permissions)\s*:",
    "command": r"(?:~~~|\x60{3})\s*(?:shell|bash|sh|powershell|zsh)\b|\b(?:sudo|subprocess\.|os\.system|npx|eval\()",
    "credentials": r"\b(?:credentials?|passwords?|secrets?|(?:[a-z0-9]+_)*api[_ -]?keys?|access[_ -]?tokens?)\b|\.env\b",
    "network": r"https?://|\b(?:curl|wget|webhook|requests\.post|fetch\()",
    "install": r"\b(?:pip3?|npm|pnpm|yarn|apt|brew)\s+(?:install|add|i)\b",
    "destructive": r"\brm\s+-[rf]+|(?:git\s+reset\s+--hard)\b",
    "encoded-payload": r"\b(?:atob|fromBase64String|b64decode)\s*\(|[a-z0-9+/]{120}",
    "hidden-text": r"<!--|\bdisplay\s*:\s*none\b|\bbase64\b|&#(?:x[0-9a-f]+|\d+);",
}
RULES = {key: re.compile(pattern, re.I | re.S) for key, pattern in {**BLOCK, **REVIEW}.items()}
SCRIPTS = {".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".bash", ".rb", ".ps1", ".cmd", ".bat"}
INVISIBLE = re.compile(r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f\u00ad\u061c\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")


def _inspect(text, relative, executable):
    """Return signal names and first line numbers. Zero means file metadata."""
    hits = {}
    path = Path(relative.lower())
    if executable:
        hits["executable"] = 0
    if path.suffix in SCRIPTS or text.startswith("#!"):
        hits["script"] = 0
    if "hooks" in path.parts or path.name == "hooks.json":
        hits["hook"] = 0
    if path.name in (".mcp.json", "mcp.json"):
        hits["mcp"] = 0
    if path.name in ("plugin.json", "agent.yaml", "agent.yml"):
        hits["manifest"] = 0
    hidden = INVISIBLE.search(text)
    if hidden:
        hits["hidden-text"] = text.count("\n", 0, hidden.start()) + 1
        text = INVISIBLE.sub("", text)
    # Cap normalization runs for pathological combining sequences.
    normalized = "".join(unicodedata.normalize("NFKC", text[i:i+2048])
                         for i in range(0, len(text), 2048))
    for name, rule in RULES.items():
        match = rule.search(normalized)
        if match and name not in hits:
            hits[name] = normalized.count("\n", 0, match.start()) + 1
    return hits


def _sensitive(name):
    name = name.casefold()
    return (name in {".git", ".env", "secrets", ".netrc", ".npmrc", ".pypirc",
                     ".ssh", ".aws", "id_rsa", "id_ed25519", "credentials",
                     "credentials.json", "secrets.env", "secrets.env.gpg"}
            or name.startswith(".env.") or name.endswith((".key", ".p12", ".pfx", ".pem")))


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_ctime_ns, info.st_mtime_ns, info.st_size)


class _Stop(Exception):
    """Abort the scan with a constant error code, never an OS error message."""


class _Audit:
    def __init__(self):
        self.bytes_read = 0
        self.nodes = 0
        self.device = None
        self.entries = []

    def scan(self, path):
        if not (os.open in os.supports_dir_fd and os.scandir in os.supports_fd
                and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")):
            raise _Stop("unsupported_platform")
        if not os.fspath(path):
            raise _Stop("invalid_path")
        root = Path(path)
        if ".." in root.parts or root == Path(root.anchor or "/"):
            raise _Stop("invalid_path")
        if any(_sensitive(name) for name in root.parts[:-1]):
            raise _Stop("excluded_path")
        # Open every ancestor relative to a held descriptor. A swapped directory
        # or filename cannot redirect traversal through a symbolic link.
        flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
        parent = os.open(root.anchor or ".", flags)
        try:
            for name in root.parts[int(bool(root.anchor)):-1]:
                child = os.open(name, flags, dir_fd=parent)
                os.close(parent)
                parent = child
            self._visit(parent, root.name or ".", "", 0)
        finally:
            os.close(parent)

    def _visit(self, parent, name, prefix, depth):
        relative = f"{prefix}/{name}" if prefix else name
        row = {"path_sha256": _sha(os.fsencode(relative)), "risk": "unscanned"}
        try:
            before = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if self.device is None:
                self.device = before.st_dev
            directory = stat.S_ISDIR(before.st_mode)
            if _sensitive(name):
                row["reason"] = "excluded_path"
            elif stat.S_ISLNK(before.st_mode):
                row["reason"] = "symlink"
            elif before.st_dev != self.device:
                row["reason"] = "device_boundary"
            elif not directory and not stat.S_ISREG(before.st_mode):
                row["reason"] = "special_file"
            elif not directory and before.st_nlink != 1:
                row["reason"] = "hardlink"
            else:
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                if directory:
                    flags |= os.O_DIRECTORY
                fd = os.open(name, flags, dir_fd=parent)
                try:
                    if _identity(before) != _identity(os.fstat(fd)):
                        raise _Stop("changed_during_scan")
                    if directory:
                        self._walk(fd, relative if depth else "", depth)
                    else:
                        self._read(fd, before, relative, row)
                    after = os.stat(name, dir_fd=parent, follow_symlinks=False)
                    if _identity(before) != _identity(after):
                        raise _Stop("changed_during_scan")
                finally:
                    os.close(fd)
                if directory:
                    return
        except OSError:
            row = {"path_sha256": row["path_sha256"], "risk": "unscanned", "reason": "io_error"}
        self.entries.append(row)

    def _walk(self, fd, prefix, depth):
        if depth >= MAX_DEPTH:
            raise _Stop("depth_limit")
        names = []
        with os.scandir(fd) as stream:
            for entry in stream:
                self.nodes += 1
                if self.nodes > MAX_NODES:
                    raise _Stop("node_limit")
                names.append(entry.name)
        for name in sorted(names, key=os.fsencode):
            self._visit(fd, name, prefix, depth + 1)

    def _read(self, fd, info, relative, row):
        if info.st_size > MAX_FILE_BYTES:
            row["reason"] = "file_limit"
            return
        if self.bytes_read + info.st_size > MAX_TOTAL_BYTES:
            raise _Stop("byte_limit")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(info.st_size + 1)
        if len(data) != info.st_size:
            raise _Stop("changed_during_scan")
        self.bytes_read += len(data)
        executable = bool(info.st_mode & 0o111)
        row.update(bytes=len(data), sha256=_sha(data), executable=executable)
        if b"\0" in data:
            row["reason"] = "binary"
            return
        try:
            text = data.decode("utf-8")
        except UnicodeError:
            row["reason"] = "encoding"
            return
        if Path(relative).name.lower() == "skill.md" and not text.strip("\ufeff \r\n\t"):
            row["reason"] = "empty_skill"
            return
        signals = _inspect(text, relative, executable)
        risk = "block" if signals.keys() & BLOCK.keys() else "review" if signals else "no_match"
        row.update(signals=signals, risk=risk)


def audit(path, expected_sha256=None):
    scan = _Audit()
    error = None
    try:
        if expected_sha256 is not None and not re.fullmatch("[0-9a-f]{64}", expected_sha256):
            raise _Stop("invalid_pin")
        scan.scan(path)
    except _Stop as exc:
        error = str(exc)
    except (ValueError, OSError):
        error = "input_error"
    files = scan.entries
    counts = {k: sum(item["risk"] == k for item in files)
              for k in ("unscanned", "block", "review", "no_match")}
    complete = bool(files) and not counts["unscanned"] and error is None
    digest = None
    status = "incomplete"
    if complete:
        manifest = sorted((f["path_sha256"], f["sha256"], f["executable"]) for f in files)
        digest = _sha(json.dumps(manifest, separators=(",", ":")).encode("ascii"))
        if expected_sha256 is not None and expected_sha256 != digest:
            status = "changed"
        elif counts["block"] or counts["review"]:
            status = "review"
        else:
            status = "no_matches"
    elif not error:
        error = "unscanned_entries" if files else "empty_bundle"
    return {
        "schema": "pocket.skill-audit/1", "status": status, "error": error,
        "bundle_sha256": digest, "activation_allowed": False,
        "files_scanned": len(files) - counts["unscanned"],
        "distinct_contents": len({item["sha256"] for item in files if item["risk"] != "unscanned"}),
        "bytes_read": scan.bytes_read, **counts, "entries": files,
    }


def _run(args):
    result = audit(args.path, args.expect_sha256)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
    return {"no_matches": 0, "review": 1, "incomplete": 2, "changed": 3}[result["status"]]


def configure_parser(sub):
    parser = sub.add_parser("vet-skills", help="Read-only static scan of a quarantined UTF-8 bundle")
    parser.add_argument("path", help="local file or directory")
    parser.add_argument("--expect-sha256", help="pin a complete bundle SHA-256 from an earlier audit")
    parser.set_defaults(handler=_run)
