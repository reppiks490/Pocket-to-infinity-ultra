import json, os, re
base=os.path.expanduser("~/workspace/pocket-to-infinity/snapshots/snapshot-20261230T021838Z")
links={}
for line in open(f"{base}/batch00.log"):
    try: d=json.loads(line)
    except: continue
    if d.get("status")=="published": links[os.path.basename(d["path"])]=(d["expires_at"],d["url"])
for line in open(f"{base}/STORAGE-LINKS.md"):
    m=re.match(r"- (pocket-archive\.tar\.zst\.part\d{4}) \(expires ([^)]+)\): (\S+)",line)
    if m: links[m.group(1)]=(m.group(2),m.group(3))
names=sorted(links)
out=["# ACCESS — Pocket archive parts download","",
"Snapshot `snapshot-20261230T021838Z`, 25GB archive, 501 chunks of 50MiB (part0000–part0500).",
f"**Linked: {len(names)}/501.** Links expire ~48h from upload (per-file expiry below); anyone with a link can download. No secrets in archive.","",
"## Download + restore",
"1. Download ALL 501 chunks.",
"2. `cat pocket-archive.tar.zst.part* > pocket-archive.tar.zst`",
"3. Verify whole-archive SHA-256 = `8372747c24e623d11dc57e05561082c39f74b6a2387a3e4b55e51f608d0c4bc7` — mismatch = stop, report, do not unpack.",
"4. Restore per HANDOFF.md / restore.py.",
"5. **T-001 owner:** upload parts to GitHub Releases before link expiry. 0 Releases currently is expected — Muse's GitHub connector cannot create releases or upload release assets; the T-001 workspace with `gh` CLI + owner auth does that step after downloading.","",
"## Chunk links",""]
for n in names:
    exp,url=links[n]; out.append(f"- {n} (expires {exp}): {url}")
open(os.path.expanduser("~/workspace/pocket-to-infinity/repo-brain/ACCESS.md"),"w").write("\n".join(out)+"\n")
print(len(names), names[0], names[-1])
