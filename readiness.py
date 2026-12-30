"""Report Wave U2 status without opening, importing or executing a candidate file."""
from collections import Counter
from contextlib import closing
from pathlib import Path
import hashlib
import re
import sqlite3

from activation import category

REPORT = Path(__file__).resolve().parent / "reports" / "REPORT-ACTIVATION-WAVE-U2.md"


def queue():
    content = REPORT.read_bytes()
    items = []
    for line in content.decode("utf8").splitlines():
        if not line.startswith("| "):
            continue
        cells = [part.strip() for part in line.strip("|").split("|")]
        if len(cells) == 5 and cells[1].isdecimal():
            source, idx, license_name, _, _ = cells
            group, rank = "frontier", None
        elif len(cells) == 6 and cells[0].isdecimal():
            rank, source, _, license_name, refs, _ = cells
            idx = refs.split("/")[1].strip().split(",")[0].rstrip("…")
            group, rank = "phase1", int(rank)
        else:
            continue
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", source):
            raise ValueError("Unexpected source format")
        items.append({"artifact": source, "group": group, "rank": rank, "sample_idx": int(idx),
                      "reported_license": license_name, "requires_license_review": "unclassified" in license_name,
                      "requires_weights_review": source == "google-research/timesfm"})
    if (len(items) != 20 or len({r["sample_idx"] for r in items}) != 20
            or len({r["artifact"] for r in items}) != 20
            or sum(r["group"] == "frontier" for r in items) != 5):
        raise ValueError("Review changed Wave U2 table")
    return hashlib.sha256(content).hexdigest(), items


def audit(root):
    source_hash, items = queue()
    db = root.resolve() / "index/catalog.sqlite"
    available = db.is_file()
    if db.is_symlink() or db.parent.is_symlink() or (db.exists() and not available):
        raise ValueError("Expected a regular registry")
    matches = {}
    if available:
        # A restored, quiescent copy only. Never infer activation from an index match.
        if any(Path(str(db) + suffix).exists() for suffix in ("-wal", "-journal")):
            raise ValueError("Require a standalone snapshot")
        with closing(sqlite3.connect(db.as_uri() + "?immutable=1&mode=ro", uri=True)) as c:
            c.execute("PRAGMA query_only=ON")
            c.execute("PRAGMA trusted_schema=OFF")
            if c.execute("SELECT type FROM sqlite_schema WHERE name='invoke_registry'").fetchone() != ("table",):
                raise ValueError("Missing invoke_registry table")
            c.row_factory = sqlite3.Row
            ids = [r["sample_idx"] for r in items]
            sql = ("SELECT idx,substr(name,1,256) as name,substr(invoke_status,1,128) as invoke_status,"
                   "substr(installed_path,1,2048) as installed_path FROM invoke_registry WHERE idx IN (" +
                   ",".join("?" for _ in ids) + ") LIMIT 21")
            for row in c.execute(sql, ids):
                if row["idx"] in matches:
                    raise ValueError("Ambiguous registry ID")
                matches[row["idx"]] = dict(row)
    for item in items:
        row = matches.get(item["sample_idx"])
        item["sample_status"] = category(row) if row else ("missing" if available else "unknown")
        # An index alone does not verify repository identity. Never output registry strings.
        if row:
            slug = item["artifact"].lower()
            path = str(row["installed_path"]).lower().rstrip("/")
            item["slug_matches"] = str(row["name"]).lower() == slug or path.endswith("/" + slug)
    return {"wave": "U2", "source_sha256": source_hash, "approval": "separate_explicit_approval_required",
            "catalog_available": available, "candidates": len(items), "registry_samples": len(matches),
            "sample_counts": dict(Counter(r["sample_status"] for r in items)),
            "sample_slug_match_counts": dict(Counter(
                "matched" if r.get("slug_matches") is True else
                "mismatched" if r.get("slug_matches") is False else "unknown" for r in items)),
            "dispatches": 0, "registry_changes": 0, "activated": 0, "items": items}
