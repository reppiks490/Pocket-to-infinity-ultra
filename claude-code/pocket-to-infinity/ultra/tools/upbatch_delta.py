import subprocess, json, sys, os
# usage: upbatch_delta.py <count>  -- uploads next <count> unpublished files
# resume log: <snapshot>/upload-log.jsonl (one JSON line per published file, flushed live)
base = os.path.expanduser("~/workspace/pocket-to-infinity/snapshots/delta-20261231T034900Z")
log_path = os.path.join(base, "upload-log.jsonl")
done = {}
if os.path.exists(log_path):
    for line in open(log_path):
        try: d = json.loads(line)
        except Exception: continue
        if d.get("status") == "published":
            done[os.path.basename(d["path"])] = d
order = [f"pocket-delta.tar.zst.part{i:04d}" for i in range(370)] + ["SHA256SUMS", "SNAPSHOT.txt"]
missing = [n for n in order if n not in done]
count = int(sys.argv[1]) if len(sys.argv) > 1 else 28
sel = missing[:count]
print(f"already published {len(done)}/372; this batch {len(sel)}: {sel[0] if sel else '-'}..{sel[-1] if sel else '-'}", flush=True)
if not sel:
    sys.exit(0)
args = ["/opt/hatch/bin/remote-storage", "upload-files"]
for n in sel:
    args += ["--path", os.path.join(base, n)]
args += ["--ttl-hours", "48"]
p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
ok = 0
with open(log_path, "a") as log:
    for line in p.stdout:
        line = line.strip()
        if not line:
            continue
        try: d = json.loads(line)
        except Exception:
            print("NONJSON:", line[:300], flush=True); continue
        if d.get("status") == "published":
            log.write(json.dumps(d) + "\n"); log.flush(); os.fsync(log.fileno())
            ok += 1
            print(f"published {os.path.basename(d['path'])} expires {d.get('expires_at')} ({ok}/{len(sel)})", flush=True)
        else:
            print("STATUS:", json.dumps(d)[:500], flush=True)
err = p.stderr.read()
rc = p.wait()
if err.strip():
    print("STDERR:", err[-1000:], file=sys.stderr)
print(f"BATCH published {ok}/{len(sel)} exit {rc}; total now {len(done)+ok}/372")
sys.exit(0 if ok == len(sel) and rc == 0 else 1)
