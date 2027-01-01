import json, os
# Regenerate fresh-fix-stage/ACCESS.md = remote ACCESS.md (staged copy)
# + FRESH-DELTA section built from segment upload logs. Run after each
# upload batch; push ACCESS.md only when all segments linked (or partial
# with explicit linked count in header).
base = os.path.expanduser("~/workspace/pocket-to-infinity")
snap = os.path.join(base, "snapshots/fresh-delta-20261231T135317Z")
stage = os.path.join(base, "fresh-fix-stage")
access = open(os.path.join(stage, "ACCESS.md")).read()
marker = "\n## FRESH-DELTA archive 2026-12-31 (supersedes broken wave-6 delta)\n"
if marker.strip() in access:
    access = access.split(marker)[0] + "\n"
segs = []
total_pub = total_files = 0
for seg in range(4):
    d = os.path.join(snap, f"segment-{seg}")
    snap_txt = open(os.path.join(d, "SNAPSHOT.txt")).read()
    sha = [l for l in snap_txt.splitlines() if "pocket-fresh-delta" in l and len(l.split()[0]) == 64][0]
    chunks = [l for l in snap_txt.splitlines() if l.startswith("chunks:")][0]
    nbytes = [l for l in snap_txt.splitlines() if l.startswith("bytes:")][0]
    links = {}
    log = os.path.join(d, "upload-log.jsonl")
    if os.path.exists(log):
        for line in open(log):
            try: r = json.loads(line)
            except Exception: continue
            if r.get("status") == "published":
                links[os.path.basename(r["path"])] = r
    parts = sorted(f for f in os.listdir(d) if ".part" in f)
    order = parts + ["SHA256SUMS", "SNAPSHOT.txt"]
    total_pub += len(links); total_files += len(order)
    segs.append((seg, sha, chunks, nbytes, order, links))
out = [access.rstrip() + "\n", marker]
out.append(
    "Segmented archive `fresh-delta-20261231T135317Z`, 4 segments, "
    f"{sum(len(s[4])-2 for s in segs)} chunks of 50MiB + 8 meta files. "
    f"**Linked: {total_pub}/{total_files}.** Links expire ~48h from upload "
    "(per-file expiry below); anyone with a link can download. No secrets.\n\n"
    "Supersedes BROKEN `delta-20261231T034900Z` (91/370 parts missing locally, "
    "never uploaded: part0182-0248, part0252-0275; its 90 published links expire "
    "2027-01-02 — do not rely on it; local parts deleted 2026-12-31, source retained).\n\n"
    "Scope: ALL Pocket content added/modified since full-delta-20261230T214330Z "
    "(279 download/installed/by-kind entry dirs balanced across 4 segments; segment 0 "
    "also whole small trees ultra/index incl consistent catalog-snapshot.sqlite/app/"
    "site-fix/downloads/staging/repo-brain/auditable-handoff-2333/pushall-stage/"
    "activated excl venv/root files/skill/sugra). Catalog 20,175 records.\n\n"
    "Restore: download ALL segment chunks, `cat pocket-fresh-delta-segN.tar.zst.part* "
    "> pocket-fresh-delta-segN.tar.zst` per segment, verify whole SHA-256 below "
    "(mismatch = stop, report, do not unpack), unpack each into same root. "
    "Combined with Dec29 501 + full-delta 404 = entirety. "
    "**T-001 owner:** upload to GitHub Releases before link expiry.\n")
for seg, sha, chunks, nbytes, order, links in segs:
    out.append(f"\n### Segment {seg} — linked {len(links)}/{len(order)}\n")
    out.append(f"- {chunks}; {nbytes}\n- whole SHA-256: `{sha}`\n")
    for name in order:
        r = links.get(name)
        if r:
            out.append(f"- {name} (expires {r.get('expires_at')}): {r.get('url')}\n")
        else:
            out.append(f"- {name}: NOT YET LINKED\n")
text = "".join(out)
open(os.path.join(stage, "ACCESS.md"), "w").write(text)
print(f"ACCESS.md rebuilt: linked {total_pub}/{total_files}, {len(text)} bytes")
