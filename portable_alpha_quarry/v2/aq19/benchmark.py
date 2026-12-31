"""Pinned independent synthetic benchmark for AQ06-V2 only."""
import base64,hashlib,io,itertools,json,os,platform,random,statistics,subprocess,sys,time,zipfile
ZIP_SHA="1a40763f9ff3703e859fb9ac8dab7f28387e77710e5c7260fcff3069393c49c6"
SOURCE_SHA="1ee9f3e7a3233642100efcd1eed388a5708b4885529ea28f7ba0e8ab172fa703"
HEAD="63718e1911a4c8d33dd240287e2ee13a3d5f5659"
WRAPPER="""import json,os,subprocess,sys,time
try:
 import resource
except ImportError:
 resource=None
data=sys.stdin.buffer.read()
start=time.perf_counter_ns()
p=subprocess.run([sys.executable,'-I','-B','-c',sys.argv[1]],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15)
elapsed=time.perf_counter_ns()-start
peak=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss if resource and sys.platform.startswith('linux') else None
assert not p.stderr
print(json.dumps({'elapsed_ns':elapsed,'child_peak_rss_kib_linux':peak,'returncode':p.returncode,'answer':p.stdout.decode()}))
"""
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def load_source(blob):
    if sha(blob)!=ZIP_SHA:raise ValueError("source ZIP pin mismatch")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if z.testzip() is not None:raise ValueError("source CRC")
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split("  ")
            if sha(z.read(n))!=h:raise ValueError("source member mismatch")
        source=z.read("assignment.py")
    if sha(source)!=SOURCE_SHA:raise ValueError("source pin mismatch")
    return source.decode()
def matrix(n):
    rng=random.Random(20261231+n)
    planted=list(range(n));rng.shuffle(planted)
    a=[]
    for i,j in enumerate(planted):
        base=rng.randint(-100,100)
        row=[base+rng.randint(1,1000) for _ in range(n)];row[j]=base;a.append(row)
    return a,planted
def verify_feasible(a,r):
    assert r["status"]=="optimal"
    cols=r["columns"]
    assert len(cols)==len(a)==len(set(cols))
    assert all(type(j) is int and 0<=j<len(a[0]) and a[i][j] is not None for i,j in enumerate(cols))
    assert r["cost"]==sum(a[i][j] for i,j in enumerate(cols))
def measure(source,value):
    data=value if isinstance(value,bytes) else encode(value)
    env={"HOME":"/nonexistent","LANG":"C.UTF-8","PATH":os.defpath}
    p=subprocess.run([sys.executable,"-I","-B","-c",WRAPPER,source],input=data,stdout=subprocess.PIPE,
                     stderr=subprocess.PIPE,env=env,timeout=25,check=True)
    assert not p.stderr
    r=json.loads(p.stdout)
    answer=r.pop("answer").encode()
    return r,json.loads(answer),sha(answer)
def benchmark(blob):
    source=load_source(blob)
    results=[];timing=[]
    for n in (4,8,12,16):
        a,planted=matrix(n)
        lower=sum(min(row) for row in a)
        assert len(set(planted))==n and sum(a[i][j] for i,j in enumerate(planted))==lower
        oracle=None
        if n<=8:
            oracle=min((sum(a[i][j] for i,j in enumerate(p)),p) for p in itertools.permutations(range(n)))
            assert oracle==(lower,tuple(planted))
        hashes=[];runs=[]
        for _ in range(3):
            m,r,h=measure(source,{"costs":a});verify_feasible(a,r)
            assert m["returncode"]==0 and r["cost"]==lower and r["columns"]==planted
            hashes.append(h);runs.append(m)
        assert len(set(hashes))==1
        results.append({"n":n,"matrix_sha256":sha(encode({"costs":a})),"result_sha256":hashes[0],
                        "cost":lower,"columns":planted,"analytic_lower_bound_verified":True,
                        "brute_force_verified":oracle is not None,"runs":3})
        timing.append({"n":n,"runs":runs,"median_elapsed_ns":int(statistics.median(x["elapsed_ns"] for x in runs)),
                       "peak_rss_kib_linux_max":max((x["child_peak_rss_kib_linux"] for x in runs if x["child_peak_rss_kib_linux"] is not None),default=None)})
    # Distinct boundary and refusal controls, with separately verified Hall certificate.
    m,r,h=measure(source,{"costs":[[0]*4 for _ in range(4)]})
    assert m["returncode"]==0 and r=={"status":"optimal","cost":0,"columns":[0,1,2,3]}
    tie_hash=h
    a=[[i+j for j in range(15)]+[None] for i in range(16)]
    m,r,h=measure(source,{"costs":a})
    assert m["returncode"]==0 and r["status"]=="infeasible"
    w=r["witness"];rows=w["rows"];cols=w["neighbor_columns"]
    assert rows==sorted(set(rows)) and all(0<=i<len(a) for i in rows)
    assert cols==sorted({j for i in rows for j,v in enumerate(a[i]) if v is not None})
    assert w["deficiency"]==len(rows)-len(cols)>0
    controls={"tie_result_sha256":tie_hash,"hall_result_sha256":h,"hall_deficiency":w["deficiency"],"refusals":[]}
    for label,req in [("17_columns",{"costs":[[0]*17]}),("boolean",{"costs":[[True]]}),
                      ("ragged",{"costs":[[1],[2,3]]}),("oversize",b" "*262145)]:
        m,r,h=measure(source,req)
        assert m["returncode"]==2 and r=={"error":"invalid_request"}
        controls["refusals"].append({"case":label,"result_sha256":h})
    deterministic={"source_head":HEAD,"source_zip_sha256":ZIP_SHA,"source_file_sha256":SOURCE_SHA,
                   "scale_results":results,"controls":controls}
    return {"deterministic":deterministic,"deterministic_receipt_sha256":sha(encode(deterministic)),
            "performance":timing,"environment":{"python":sys.version.split()[0],"platform":sys.platform,
                                                "architecture":platform.machine(),"child_rss_unit":"KiB on Linux only",
                                                "wall_time_includes_solver_process_startup":True}}
def main():
    try:
        blob=sys.stdin.buffer.read(20000)
        print(json.dumps(benchmark(blob),sort_keys=True,indent=2))
        return 0
    except (ValueError,zipfile.BadZipFile):
        print('{"error":"source_pin_mismatch"}');return 2
if __name__=="__main__":sys.exit(main())
