"""Cold CLI/stdio benchmark for exact native v14, ordinary synthetic inputs."""
import csv,hashlib,io,json,math,pathlib,statistics,subprocess,sys,time
from fractions import Fraction as F
from collections import Counter
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
T="math.exact_weighted_trim";C="data.weighted_trim_csv_roundtrip"
def call(name,a,mode,deny=False):
    start=time.perf_counter()
    if mode=="cli":
        p=subprocess.run(BASE+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=15)
        ms=(time.perf_counter()-start)*1000
        if deny:assert p.returncode!=0 and not p.stdout;return None,ms
        assert p.returncode==0,p.stderr
        return json.loads(p.stdout),ms
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=15,check=True)
    ms=(time.perf_counter()-start)*1000
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="14.0.0"
    if deny:assert z["error"]["code"]==-32602;return None,ms
    return json.loads(z["result"]["content"][0]["text"]),ms
def fixture(rows,k):
    scale=math.lcm(*(w.denominator for _,w in rows))
    mass=sorted(v for v,w in rows for _ in range(int(w*scale)))
    mid=mass[k:len(mass)-k];wins=[min(max(v,mid[0]),mid[-1]) for v in mass]
    raw=json.dumps({"trim_each_tail":str(F(k,len(mass))),"observations":[{"value":str(v),"weight":str(w)} for v,w in rows]},separators=(",",":"))
    expect={"mean":str(sum(mass)/len(mass)),"trimmed_mean":str(sum(mid)/len(mid)),"winsorized_mean":str(sum(wins)/len(wins)),"median":str(mass[(len(mass)-1)//2]),"retained_weight":str(F(len(mid),scale)),"bins":[{"value":str(v),"weight":str(F(w,scale)),"retained_weight":str(F(Counter(mid)[v],scale))} for v,w in sorted(Counter(mass).items())]}
    return {"json_text":raw},expect
def decode(r):
    b=r["csv"].encode();assert len(b)==r["bytes"] and hashlib.sha256(b).hexdigest()==r["sha256"]
    rows=list(csv.reader(io.StringIO(r["csv"],newline=""),strict=True));assert rows[0]==["kind","key","value","weight","retained_weight"]
    out={"bins":[]}
    for k,n,v,w,t in rows[1:]:
        assert not any(x.startswith(("=","+","-","@")) for x in (k,n,v,w,t))
        if k=="field":out[n]=int(v[2:]) if v.startswith("i:") else v[2:]
        else:out["bins"].append({"value":n[2:],"weight":w[2:],"retained_weight":t[2:]})
    return out
def run():
    fixtures=[
      ("workshop measurement spread",[(F(-8),F(2)),(F(3),F(6)),(F(20),F(1)),(F(200),F(1))],1),
      ("fractional survey sample weights",[(F(-4,3),F(1,2)),(F(1,3),F(2,3)),(F(8,3),F(5,6)),(F(100),F(0))],2),
      ("64 synthetic calibration readings",[(F(i-32,7),F(1+i%4,4)) for i in range(64)],21)
    ]
    results={};digests={}
    for mode in ("cli","stdio"):
        times=[];entries=[]
        for label,rows,k in fixtures:
            a,expected=fixture(rows,k)
            r,elapsed=call(T,a,mode);times.append(elapsed)
            assert all(r[key]==v for key,v in expected.items())
            assert r["input_sha256"]==hashlib.sha256(a["json_text"].encode()).hexdigest()
            c,elapsed=call(C,a,mode);times.append(elapsed);assert decode(c)==r
            entries.append({"task":label,"mean":r["mean"],"trimmed_mean":r["trimmed_mean"],"winsorized_mean":r["winsorized_mean"],"bins":len(r["bins"]),"csv_bytes":c["bytes"],"csv_sha256":c["sha256"],"result_sha256":hashlib.sha256(json.dumps(r,sort_keys=True,separators=(",",":")).encode()).hexdigest()})
        for name in (T,C):
            for a in ({"json_text":"{}"},{"json_text":'{"trim_each_tail":"1/2","observations":[{"value":"1","weight":"1"}]}'},):
                call(name,a,mode,True)
        results[mode]={"cold_successes":6,"refusals":4,"median_ms":round(statistics.median(times),2),"min_ms":round(min(times),2),"max_ms":round(max(times),2),"tasks":entries}
    assert results["cli"]["tasks"]==results["stdio"]["tasks"]
    print(json.dumps({"source_commit":"34d67eeaaba99c89ee174082793cb55ec413f62e","fixed_methods":62,"scope":"local fresh process only, deterministic finite-unit reference; no AI performance or remote host inference","results":results},indent=2))
if __name__=="__main__":run()
