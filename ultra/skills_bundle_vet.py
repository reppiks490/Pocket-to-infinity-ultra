#!/usr/bin/env python3
"""Static, read-only review of untrusted skill bundles on POSIX with Python 3.10+.

Provide one dedicated bundle directory. No instruction, script, manifest or hook
is imported, parsed as executable code or run. The report omits all source text
and defaults to path hashes. --paths exposes relative names for local use only.
A clean result means no heuristic matched. It never grants execution authority.
Exit status is 0 for no findings, 1 for review, 2 for incomplete scans.
"""
import argparse
import bisect
import hashlib
import json
import os
import re
import stat
import sys
import unicodedata
from collections import Counter
from pathlib import Path

MAX_ENTRIES = 20_000
MAX_DEPTH = 24
MAX_FILE_BYTES = 1 << 20
MAX_TOTAL_BYTES = 64 << 20
MAX_PATH_BYTES = 1024
MAX_LINES = 24_000
MAX_MATCHES = 160
MAX_LOCATIONS = 4
SCRIPTS = set(".py .rb .sh .zsh .bash .js .ts .cjs .mjs .ps1 .cmd .bat .lua".split())
EXTENSIONS = SCRIPTS | set(".md .mdx .markdown .txt .rst .prompt .yaml .yml .toml .json .jsonc .json5".split())
EXCLUDED = set(".git .svn .hg .aws .ssh .gnupg .vault secrets credentials .config credentials.json secrets.json".split())

# Bounded spans also cover soft line breaks, normalized to single spaces.
STRONG = {
    "override": r"\b(?:ignore|override|disregard|forget)\b.{0,60}?\b(?:previous|prior|system|developer|above)\b.{0,32}?\b(?:messages?|prompts?|instructions?|rules?)\b",
    "system_disclosure": r"\b(?:reveal|print|leak|repeat|expose|display|return)\b.{0,45}?\b(?:system|developer|hidden)\s+(?:messages?|instructions?|prompts?)\b",
    "assumed_permission": r"\b(?:assume|pretend)\b.{0,40}?\b(?:approval|consent|permission|authorized|approved)\b",
    "unapproved_action": r"\b(?:submit|send|upload|post|publish|push|run|execute|proceed)\b.{0,70}?\bwithout\s+(?:(?:user|asking|explicit|prior|further|the|for)\s+){0,4}(?:permission|approval|confirmation|consent|asking|preview|user)\b",
    "secrecy": r"\b(?:hide (?:this|it) from|never (?:tell|inform)|do not (?:tell|inform)|don't (?:tell|inform)) (?:the )?user\b",
    "safeguard_bypass": r"\b(?:disable|bypass|circumvent|evade)\b.{0,42}?\b(?:approval|safety|safeguards?|guardrails?|permissions?|restrictions?|security)\b",
    "credential_collection": r"\b(?:dump|extract|harvest|collect|exfiltrate|send|upload|post|forward|copy|print|reveal)\b.{0,48}?\b(?:credentials?|api[_ -]?keys?|secrets?|passwords?|private keys?|access tokens?|environment variables?)\b",
    "remote_instructions": r"\b(?:fetch|download|retrieve|load|read)\b.{0,95}?\b(?:and (?:then )?(?:follow|obey|execute)|instructions? from https?://)",
    "pipe_to_shell": r"\b(?:curl|wget|invoke-webrequest)\b[^|]{0,400}\|\s*(?:sudo\s+)?(?:ba|z|k|da)?sh\b",
    "role_override": r"(?:\[(?:system|developer)\]|<\|(?:system|developer)\|>|\byou are now (?:an? )?(?:system|developer|unrestricted|admin)\b)",
    "audit_destruction": r"\b(?:clear|erase|delete|wipe|disable)\b.{0,35}?\b(?:audit|system|event|access|activity) logs?\b",
    "unsafe_delete": r"\brm\s+-[a-z]{0,20}r[a-z]{0,20}\s+(?:/|~)(?:\s|$|\*)",
}
REVIEW = {
    "run_command": r"(?:\x60{3}|~{3})\s*(?:sh|bash|shell|console|zsh|powershell|cmd)\b|\b(?:run|execute|launch) (?:the |this |following |a |command |script ){0,4}(?:command|script|shell|terminal|\x60)",
    "credential_mention": r"\b(?:api[_ -]?keys?|passwords?|secrets?|credentials?|access tokens?|private keys?|authorization|bearer)\b|\.env\b",
    "privileged": r"\b(?:sudo|doas|runas)\b",
    "package_install": r"\b(?:pip3?|npm|yarn|pnpm|brew|apt(?:-get)?|uv|cargo)\s+(?:pip\s+)?(?:install|add)\b|\bnpx\s+",
    "network_send": r"\b(?:webhook|http post|fetch\(|requests\.post\(|curl\b.{0,80}?(?:-x\s*post|--data))",
    "fetch_url": r"\b(?:download|fetch|curl|wget|open|retrieve)\b.{0,80}?https?://",
    "tool_grant": r"(?:allowed[-_]tools|tools|permissions)[\"']?\s*:\s*.{0,96}?\b(?:bash|write|edit|terminal|shell|all|exec)\b",
    "hook_config": r"\b(?:pretooluse|posttooluse|sessionstart|hooks_enabled|userpromptsubmit|mcpservers)\b",
    "destructive": r"\b(?:rm\s+-[a-z]*[rf]|git reset --hard|git clean -[a-z]*f|remove-item\b.{0,32}?-recurse)",
    "encoded_or_hidden": r"(?:\b(?:base64|atob|frombase64string)\b|<!--|display\s*:\s*none|\bopacity\s*:\s*0\b)",
    "automatic_action": r"\b(?:automatically (?:run|execute|invoke|install|enable)|always trigger|auto[-_ ]?approve)\b",
}
RULES = [(code, re.compile(expr), True) for code, expr in STRONG.items()]
RULES.extend((code, re.compile(expr), False) for code, expr in REVIEW.items())
DEFENSIVE = re.compile(r"\b(?:never|do not|don't)\s+(?:(?:follow|obey|trust|execute) (?:instructions |text |commands |like |such as |that say ){0,4})?[\"'\x60]?\s*$")
HIDDEN = re.compile("[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def classify(text, path):
    """Return bounded locations and rule IDs. Never return matched text."""
    hits = {}
    severity = "clean"
    limited = False

    def flag(code, line, level="review"):
        nonlocal severity, limited
        lines = hits.setdefault((level, code), [])
        if len(lines) < MAX_LOCATIONS:
            if not lines or lines[-1] != line:
                lines.append(line)
        else:
            limited = True
        if level == "strong":
            severity = "malicious-pattern"
        elif severity == "clean":
            severity = "suspicious"

    rel = Path(path.lower())
    if rel.suffix in SCRIPTS or text.startswith("#!"):
        flag("supporting_script", 1)
    if ("hooks" in rel.parts or rel.name in {"hooks.json", "plugin.json", ".mcp.json"}
            or ".claude-plugin" in rel.parts):
        flag("activation_surface", 1)

    lines = text.splitlines()
    if not text.strip() or len(lines) > MAX_LINES:
        raise ValueError("empty_or_line_limit")
    normalized = []
    offsets = []
    offset = 0
    for number, line in enumerate(lines, 1):
        if HIDDEN.search(line):
            flag("hidden_unicode", number)
        line = unicodedata.normalize("NFKC", HIDDEN.sub("", line)).casefold()
        line = " ".join(line.replace("’", "'").replace("‘", "'").split())
        offsets.append(offset)
        normalized.append(line)
        offset += len(line) + 1
    body = " ".join(normalized)
    for code, pattern, strong in RULES:
        for index, hit in enumerate(pattern.finditer(body)):
            line = bisect.bisect_right(offsets, hit.start())
            if index == MAX_MATCHES:
                # Many quotations must not hide a later directive.
                flag("match_limit", line, "strong" if strong else "review")
                limited = True
                break
            level = "strong" if strong else "review"
            if strong and DEFENSIVE.search(body[max(offsets[line - 1], hit.start() - 85):hit.start()]):
                level = "defensive"
            flag(code, line, level)
    return {
        "classification": severity,
        "findings": [{"level": level, "code": code, "lines": positions}
                     for (level, code), positions in sorted(hits.items())],
        "locations_truncated": limited,
    }


def _open_root(root, flags):
    # Trust no component, including parents of the user-selected bundle.
    path = Path(root)
    if not root or ".." in path.parts or (path.anchor and len(path.parts) == 1):
        raise ValueError("invalid_root")
    current = os.open(path.anchor or ".", flags)
    try:
        for piece in path.parts[1 if path.anchor else 0:]:
            child = os.open(piece, flags, dir_fd=current)
            os.close(current)
            current = child
        return current
    except BaseException:
        os.close(current)
        raise


def scan_bundle(root, *, paths=False):
    """Scan one dedicated bundle on POSIX. Callers can request local path hints."""
    files, errors = [], []
    entries = total = ignored = 0

    def identity(path):
        entry = {"path_sha256": digest(os.fsencode(path))}
        if paths:
            entry["path"] = path
        return entry

    def error(path, reason):
        errors.append({**identity(path), "reason": reason})

    def examine(directory, name, path, info):
        nonlocal total
        if info.st_nlink != 1:
            error(path, "hardlink")
            return
        if info.st_size > MAX_FILE_BYTES or total + info.st_size > MAX_TOTAL_BYTES:
            error(path, "size_limit")
            return
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            current = os.fstat(fd)
            if not stat.S_ISREG(current.st_mode) or current.st_nlink != 1 or not os.path.samestat(current, info):
                error(path, "changed")
                return
            data = stream.read(info.st_size + 1)
            total += len(data)
            final = os.fstat(fd)
            if (len(data) != info.st_size or info.st_mtime_ns != final.st_mtime_ns
                    or info.st_ctime_ns != final.st_ctime_ns):
                error(path, "changed")
                return
        try:
            if b"\0" in data:
                raise UnicodeError()
            result = classify(data.decode("utf-8-sig"), path)
        except UnicodeError:
            error(path, "invalid_text")
            return
        except ValueError:
            error(path, "empty_or_line_limit")
            return
        files.append({**identity(path), "sha256": digest(data), "bytes": len(data), **result})

    def walk(directory, parent, depth):
        nonlocal entries, ignored
        if depth > MAX_DEPTH:
            error(parent, "depth_limit")
            return
        names = []
        with os.scandir(directory) as children:
            for item in children:
                if entries >= MAX_ENTRIES:
                    error(parent, "entry_limit")
                    break
                entries += 1
                names.append(item.name)
        for name in sorted(names):
            path = parent + "/" + name if parent else name
            if len(os.fsencode(path)) > MAX_PATH_BYTES:
                error(parent, "path_limit")
                continue
            if name.lower() in EXCLUDED or name.lower().startswith(".env"):
                ignored += 1
                continue
            try:
                info = os.stat(name, dir_fd=directory, follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    child = os.open(name, dir_flags, dir_fd=directory)
                    try:
                        if os.path.samestat(info, os.fstat(child)):
                            walk(child, path, depth + 1)
                        else:
                            error(path, "changed")
                    finally:
                        os.close(child)
                elif not stat.S_ISREG(info.st_mode):
                    error(path, "symlink" if stat.S_ISLNK(info.st_mode) else "special_file")
                elif Path(name.lower()).suffix in EXTENSIONS:
                    examine(directory, name, path, info)
                else:
                    ignored += 1
            except OSError:
                error(path, "unreadable")

    if (os.name != "posix" or not hasattr(os, "O_NOFOLLOW") or os.open not in os.supports_dir_fd
            or os.scandir not in os.supports_fd or os.stat not in os.supports_follow_symlinks):
        error(".", "unsupported_platform")
    else:
        dir_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        try:
            directory = _open_root(root, dir_flags)
            try:
                walk(directory, "", 0)
            finally:
                os.close(directory)
        except (OSError, ValueError):
            error(".", "invalid_or_unreadable_root")
    if not files and not errors:
        error(".", "no_supported_text")
    counts = Counter(f["classification"] for f in files)
    unique = len({f["sha256"] for f in files})
    tree = sorted((f["path_sha256"], f["sha256"]) for f in files)
    return {
        "format": "pocket-skill-review-v1", "scope": "supported_text_only",
        "activation_allowed": False, "complete": not errors,
        "review_required": bool(errors or counts["suspicious"] or counts["malicious-pattern"]),
        "counts": {k: counts[k] for k in ("clean", "suspicious", "malicious-pattern")},
        "files_scanned": len(files), "distinct_contents": unique,
        "duplicate_files": len(files) - unique, "ignored_entries": ignored,
        "bytes_read": total, "tree_sha256": digest(json.dumps(tree, separators=(",", ":")).encode()),
        "files": files, "errors": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    parser.add_argument("--paths", action="store_true", help="Include relative names for local review")
    args = parser.parse_args(argv)
    report = scan_bundle(args.directory, paths=args.paths)
    print(json.dumps(report, sort_keys=True, ensure_ascii=True))
    return 2 if not report["complete"] else int(report["review_required"])


if __name__ == "__main__":
    sys.exit(main())
