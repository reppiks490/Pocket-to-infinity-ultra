#!/usr/bin/env python3
"""Finish fresh-delta uploads in ONE remote-storage approval.

Default: dry-run (counts only, no upload, no approval card).
--run: one `remote-storage upload-files` call with every remaining file
(the tool publishes several files on one approval), streaming each
published JSON line into that segment's upload-log.jsonl with fsync,
so an interruption resumes cleanly and never re-uploads a logged file.
"""
import glob, json, os, subprocess, sys

BASE = os.path.expanduser(
    "~/workspace/pocket-to-infinity/snapshots/fresh-delta-20261231T135317Z")

def remaining():
    todo = []  # (segment_dir, filename)
    for seg in sorted(glob.glob(os.path.join(BASE, "segment-*"))):
        done = set()
        log = os.path.join(seg, "upload-log.jsonl")
        if os.path.exists(log):
            for line in open(log):
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("status") == "published":
                    done.add(os.path.basename(d["path"]))
        parts = sorted(os.path.basename(p) for p in
                       glob.glob(os.path.join(seg, "pocket-fresh-delta*.tar.zst.part*")))
        for name in parts + ["SHA256SUMS", "SNAPSHOT.txt"]:
            if name not in done and os.path.exists(os.path.join(seg, name)):
                todo.append((seg, name))
    return todo

def main():
    todo = remaining()
    total_bytes = sum(os.path.getsize(os.path.join(s, n)) for s, n in todo)
    by_seg = {}
    for s, _ in todo:
        by_seg[os.path.basename(s)] = by_seg.get(os.path.basename(s), 0) + 1
    print(f"remaining {len(todo)} files, {total_bytes/2**30:.2f} GiB, by segment {by_seg}")
    if "--run" not in sys.argv:
        print("dry-run only; pass --run to upload all in one approval")
        return 0
    if not todo:
        print("nothing to upload")
        return 0
    args = ["/opt/hatch/bin/remote-storage", "upload-files"]
    for seg, name in todo:
        args += ["--path", os.path.join(seg, name)]
    args += ["--ttl-hours", "48"]
    seg_of = {os.path.join(s, n): s for s, n in todo}
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    ok = 0
    for line in p.stdout:
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except Exception:
            print("NONJSON:", line[:300], flush=True)
            continue
        if d.get("status") == "published":
            seg = seg_of.get(d["path"]) or os.path.dirname(d["path"])
            with open(os.path.join(seg, "upload-log.jsonl"), "a") as log:
                log.write(json.dumps(d) + "\n")
                log.flush()
                os.fsync(log.fileno())
            ok += 1
            print(f"published {os.path.basename(d['path'])} expires {d.get('expires_at')} ({ok}/{len(todo)})", flush=True)
        else:
            print("STATUS:", json.dumps(d)[:500], flush=True)
    err = p.stderr.read()
    rc = p.wait()
    if err.strip():
        print("STDERR:", err[-1000:], file=sys.stderr)
    print(f"DONE published {ok}/{len(todo)} exit {rc}; still remaining {len(remaining())}")
    return 0 if ok == len(todo) and rc == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
