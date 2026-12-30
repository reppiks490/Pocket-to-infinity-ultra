import subprocess, json, sys, os
base=os.path.expanduser("~/workspace/pocket-to-infinity/snapshots/snapshot-20261230T021838Z")
start=int(sys.argv[1]); count=int(sys.argv[2])
args=["/opt/hatch/bin/remote-storage","upload-files"]; files=[]
for i in range(start,start+count):
    f=f"{base}/parts50/pocket-archive.tar.zst.part{i:04d}"
    if os.path.exists(f): args+=["--path",f]; files.append(i)
args+=["--ttl-hours","48"]
r=subprocess.run(args,capture_output=True,text=True)
print(r.stderr[-500:],file=sys.stderr); ok=0
with open(f"{base}/STORAGE-LINKS.md","a") as out:
    for line in r.stdout.splitlines():
        try: d=json.loads(line)
        except: continue
        if d.get("status")=="published":
            out.write(f"- {os.path.basename(d['path'])} (expires {d['expires_at']}): {d['url']}\n"); ok+=1
print(f"BATCH {start} published {ok}/{len(files)} exit {r.returncode}")
