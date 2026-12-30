"""Compare only the 30 published frontier worktree manifests inside the pinned tar."""
from collections import Counter
import hashlib
import posixpath

from source import CHUNK, require

MAX_FILES = 350000
MAX_PATH_BYTES = 64 * 1024 * 1024


class ManifestEvidence:
    """Do not follow links, read repo configuration, or emit any file names."""

    def __init__(self, history):
        self.lookup = {v: k for k, v in history["directory_keys"].items()}
        self.expected = history["manifests"]
        self.entries = {i: {} for i in self.expected}
        self.aliases = {i: {} for i in self.expected}
        self.skipped = Counter()
        self.repeated = Counter()
        self.total_bytes = 0
        self.num = 0
        self.labels = 0

    def observe(self, tar, member, label, rel):
        if member.isdir() or not rel:
            return
        digest = hashlib.sha256(label.encode("utf-8", "surrogateescape")).hexdigest()
        idx = self.lookup.get(digest)
        if not idx or ".git" in rel.split("/"):
            return
        if (any(x in {"", ".", ".."} for x in rel.split("/")) or
                any(c in rel for c in ("\0", "\r", "\n", "\\"))):
            self.skipped[idx] += 1
            return
        key = rel.encode("utf-8", "surrogateescape")
        self.num += 1
        self.labels += len(key)
        if member.issym() or member.islnk():
            self.labels += len(member.linkname.encode("utf-8", "surrogateescape"))
        require(self.num <= MAX_FILES and self.labels <= MAX_PATH_BYTES and
                self.total_bytes <= 16 * 1024**3, "frontier comparison bounds")
        if key in self.entries[idx] or key in self.aliases[idx]:
            self.repeated[idx] += 1
            return
        if not member.isreg() or member.sparse is not None or member.linkname:
            self.skipped[idx] += 1
            # A second, separately labelled reconstruction models a manifest
            # that counted aliases. Only match a prior or later *regular* entry
            # in the same in-memory directory map. Never access a link target.
            target = member.linkname
            if not target or target.startswith("/") or any(c in target for c in ("\0", "\r", "\n", "\\")):
                return
            if member.issym():
                local = posixpath.normpath(posixpath.join(posixpath.dirname(rel), target))
            elif member.islnk():
                prefix = "references/installed/frontier/" + label + "/"
                full = posixpath.normpath(target)
                if not full.startswith(prefix):
                    return
                local = full[len(prefix):]
            else:
                return
            if any(x in {"", ".", "..", ".git"} for x in local.split("/")):
                return
            self.aliases[idx][key] = local.encode("utf-8", "surrogateescape")
            return
        self.total_bytes += member.size
        require(self.total_bytes <= 16 * 1024**3, "frontier byte limit")
        file_hash = hashlib.sha256()
        size = 0
        with tar.extractfile(member) as content:
            while block := content.read(CHUNK):
                size += len(block)
                file_hash.update(block)
        require(size == member.size, "short archived worktree member")
        self.entries[idx][key] = (size, file_hash.hexdigest())

    @staticmethod
    def match(entries, expected):
        if len(entries) != expected["file_count"]:
            return None
        h = hashlib.sha256()
        for i, (path, (size, digest)) in enumerate(sorted(entries.items())):
            if i:
                h.update(b"\n")
            h.update(path + b"\0" + str(size).encode() + b"\0" + digest.encode())
        if h.hexdigest() == expected["manifest_sha256"]:
            return "joined"
        h.update(b"\n")
        if h.hexdigest() == expected["manifest_sha256"]:
            return "terminated"
        return None

    def results(self):
        summary = []
        states = Counter()
        for idx, expected in sorted(self.expected.items()):
            entries = self.entries[idx]
            matched = self.match(entries, expected)
            copies = {a: entries[k] for a, k in self.aliases[idx].items() if k in entries}
            expanded = self.match({**entries, **copies}, expected) if not matched and copies else None
            status = ("no_regular_files" if not entries else
                      "duplicate_path" if self.repeated[idx] else
                      "matched_regular_files" if matched else
                      "matched_with_internal_aliases" if expanded else
                      "different_file_count" if len(entries) != expected["file_count"] else
                      "digest_not_reproduced")
            states[status] += 1
            summary.append({"id": int(idx), "expected_files": expected["file_count"],
                            "regular_files": len(entries), "skipped_nonregular_or_unsupported": self.skipped[idx],
                            "duplicate_names": self.repeated[idx], "comparison": status,
                            "internal_regular_aliases": len(copies),
                            "line_end": (matched or expanded) if status.startswith("matched") else None})
        return {"records": summary, "states": dict(states), "compared_regular_bytes": self.total_bytes,
                "method": "sorted relative path NUL decimal byte size NUL sha256, LF, excluding .git",
                "followed_links": 0, "activations": 0}
