import subprocess, sys, os
# usage: pushall.py <start_batch> [end_batch_exclusive]
stage = os.path.expanduser("~/workspace/pocket-to-infinity/pushall-stage")
batches = [
 ["EXPORT-CYCLE.md","EXPORT-MANIFEST-20261231.md","ACCESS-DELTA-20261231.md","ultra/registry-state-20261231.json","ultra/mcp-wave9-enrichment.md","ultra/mcp-wave9-enrichment-meta.json","ultra/mcp_wave9_laneB.py","ultra/mcp-wave9-laneB.log"],
 ["ultra/invocable-registry-20261231.jsonl"]+[f"ultra/mcp-wave9-candidates-part{i}.json" for i in range(9)],
 ["ultra/mcp-wave9-enrichment.json"],
 ["ultra/mcp-wave9-enriched.json.part00"],
 ["ultra/mcp-wave9-enriched.json.part01"],
 ["ultra/mcp-wave9-enriched.json.part02"],
 ["ultra/mcp-wave9-enriched.json.part03"],
 ["ultra/mcp-wave9-enriched.json.part04"],
 ["ultra/mcp-wave9-enriched.json.part05","ULTRA-PROGRAM.md"],
]
start=int(sys.argv[1]) if len(sys.argv)>1 else 0
end=int(sys.argv[2]) if len(sys.argv)>2 else len(batches)
for i in range(start,end):
    paths=batches[i]
    pf=f"/tmp/pushall-paths-{i}.nul"
    with open(pf,"wb") as f:
        for p in paths: f.write(p.encode()+b"\0")
    size=sum(os.path.getsize(os.path.join(stage,p)) for p in paths)
    print(f"batch {i}: {len(paths)} files {size} bytes",flush=True)
    r=subprocess.run(["/opt/hatch/bin/github","--account","52796e9d0e2f4a70b3ce39227039c4f5","push-files","--owner","reppiks490","--repo","Pocket-to-infinity-ultra","--branch","main","--message",f"Push-all cycle 2026-12-31 batch {i}: wave9 enrichment + registry state + export manifest","--source-dir",stage,"--paths-file",pf],capture_output=True,text=True)
    print(r.stdout[-1500:],flush=True)
    if r.returncode!=0:
        print("STDERR:",r.stderr[-1500:],file=sys.stderr,flush=True)
        print(f"STOP batch {i} rc={r.returncode}"); sys.exit(1)
print("ALL BATCHES DONE")
