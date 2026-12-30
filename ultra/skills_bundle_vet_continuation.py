#!/usr/bin/env python3
"""Skills-bundle vet continuation: remaining unvetted downloaded skills.

Same pattern classes as ultra/skills_bundle_vet.py (imported, not copied).
All skill text treated as UNTRUSTED DATA: read as plain text, regex-scanned
only. Nothing executed/imported/loaded as instructions.

Scope:
  - flip_candidates: kind=skill, invoke_status=
    downloaded_quarantined_pending_vet_activation, source NOT in the
    already-vetted bundles (ECC + 7 sampled). 416 at 2026-12-29 run
    (original ~482 minus 66 activated by U2 waves).
  - activated_report_only: the 66 of the original ~482 now invocable_now
    (U2 activation). Scanned for the record; NOT flipped by this vet.
  - paperclip_malicious: idx 5183 + 6846 re-scan/hash check before flip.
Output: ultra/skills-bundle-vet-continuation-results.json
"""
import collections, hashlib, json, sqlite3, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from skills_bundle_vet import scan_text, classify, artifact_root, route_rel, summarize

ROOT = Path.home() / "workspace/pocket-to-infinity"
DB = ROOT / "index/catalog.sqlite"

VETTED_SOURCES = (
    "https://github.com/affaan-m/ECC.git",
    "https://github.com/ruvnet/ruflo.git",
    "https://github.com/K-Dense-AI/scientific-agent-skills.git",
    "https://github.com/paperclipai/paperclip.git",
    "https://github.com/TencentCloud/Octop.git",
    "https://github.com/mem0ai/mem0.git",
    "https://github.com/anthropics/claude-plugins-official.git",
    "https://github.com/NVIDIA/OpenShell.git",
)

def resolve(installed_path, source, route):
    """Try every known layout; return Path or None. No content followed."""
    cands = []
    ip = Path(installed_path) if installed_path else None
    rel = route_rel(route)
    if ip:
        sub_file = ip / "artifact-subpath.txt"
        if sub_file.is_file():
            sub = sub_file.read_text(errors="replace").strip()
            if sub:
                cands.append(ip / "download" / sub)
        if rel:
            cands.append(ip / "download" / rel)
    if rel and source and source.startswith("https://github.com/"):
        cands.append(artifact_root(source) / rel)
    seen = set()
    for c in cands:
        if str(c) in seen:
            continue
        seen.add(str(c))
        try:
            if c.is_file():
                return c
        except OSError:
            continue
    return None

def scan_rows(db, rows):
    out = []
    for idx, name, source, route, installed_path, status in rows:
        p = resolve(installed_path, source, route)
        base = dict(idx=idx, kind="skill", name=name, source=source,
                    route=route, invoke_status_before=status)
        if p is None:
            out.append({**base, "class": "metadata-only", "strong": {},
                        "suspicious": {}, "defensive_mentions": {},
                        "note": "skill file missing on disk (snapshot/clone drift)"})
            continue
        data = p.read_bytes()
        text = data.decode("utf-8", "replace")
        strong, susp, snips, defensive = scan_text(text)
        out.append({**base, "resolved_path": str(p), "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "class": classify(strong, susp), "strong": strong,
                    "suspicious": susp, "snippets": snips,
                    "defensive_mentions": defensive})
    return out

def by_source(records):
    groups = collections.defaultdict(list)
    for r in records:
        groups[r["source"]].append(r)
    return {src: summarize(recs) for src, recs in
            sorted(groups.items(), key=lambda kv: -len(kv[1]))}

def main():
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ph = ",".join("?" * len(VETTED_SOURCES))
    flip_rows = db.execute(
        f"""select r.idx,r.name,i.source,r.route_or_input,i.installed_path,i.invoke_status
            from records r join invoke_registry i on i.idx=r.idx
            where r.kind='skill'
              and i.invoke_status='downloaded_quarantined_pending_vet_activation'
              and i.source not in ({ph}) order by i.source,r.idx""",
        VETTED_SOURCES).fetchall()
    activated_rows = db.execute(
        f"""select r.idx,r.name,i.source,r.route_or_input,i.installed_path,i.invoke_status
            from records r join invoke_registry i on i.idx=r.idx
            where r.kind='skill' and i.invoke_status='invocable_now'
              and i.source not in ({ph}) order by i.source,r.idx""",
        VETTED_SOURCES).fetchall()
    paperclip_rows = db.execute(
        """select r.idx,r.name,i.source,r.route_or_input,i.installed_path,i.invoke_status
           from records r join invoke_registry i on i.idx=r.idx
           where r.idx in (5183,6846) order by r.idx""").fetchall()

    result = {}
    for key, rows in [("flip_candidates", flip_rows),
                      ("activated_report_only", activated_rows),
                      ("paperclip_malicious", paperclip_rows)]:
        recs = scan_rows(db, rows)
        result[key] = dict(summary=summarize(recs), by_source=by_source(recs),
                           records=recs)
        print(key, json.dumps(result[key]["summary"]))
        for r in recs:
            if r["class"] == "malicious-pattern":
                print("  MALICIOUS", r["idx"], r["name"], r["source"],
                      r["strong"], r.get("snippets"))
    out = ROOT / "ultra/skills-bundle-vet-continuation-results.json"
    out.write_text(json.dumps(result, indent=1))
    print("wrote", out, out.stat().st_size)

if __name__ == "__main__":
    main()
