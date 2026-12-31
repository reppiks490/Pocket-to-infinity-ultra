import subprocess, json, sys, os, glob
# usage: upbatch_generic.py <snapshot_dir> <start> <count>
base=os.path.expanduser(sys.argv[1]); start=int(sys.argv[2]); count=int(sys.argv[3])
parts=sorted(glob.glob(os.path.join(base,"pocket-full-delta.tar.zst.part*")))
sel=parts[start:start+count]
args=["/opt/hatch/bin/remote-storage","upload-files"]
for f in sel: args+=["--path",f]
args+=["--ttl-hours","48"]
r=subprocess.run(args,capture_output=True,text=True)
print(r.stderr[-500:],file=sys.stderr); ok=0
with open(os.path.join(base,"STORAGE-LINKS.md"),"a") as out:
    for line in r.stdout.splitlines():
        try: d=json.loads(line)
        except: continue
        if d.get("status")=="published":
            out.write(f"- {os.path.basename(d['path'])} (expires {d['expires_at']}): {d['url']}\n"); ok+=1
print(f"BATCH {start} published {ok}/{len(sel)} exit {r.returncode}")
