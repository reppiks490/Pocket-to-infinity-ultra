"""Fixed CLI and stdio verification of weighted trim and CSV with rational oracles."""
import csv,hashlib,io,json,pathlib,subprocess,sys
from fractions import Fraction as F
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
T="math.exact_weighted_trim"; C="data.weighted_trim_csv_roundtrip"
def call(name,a,mode,refused=False):
    if mode=="cli":
        r=subprocess.run(BASE+["call",name],input=json.dumps(a),text=True,capture_output=True,timeout=15)
        if refused:assert r.returncode!=0 and not r.stdout;return
        assert r.returncode==0,r.stderr;return json.loads(r.stdout)
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
    r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=15,check=True)
    i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="70.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
def arg(rows,t):return {"json_text":json.dumps({"trim_each_tail":t,"observations":[{"value":str(v),"weight":str(w)} for v,w in rows]},separators=(",",":"))}
def decode(r):
    b=r["csv"].encode();assert len(b)==r["bytes"] and hashlib.sha256(b).hexdigest()==r["sha256"]
    rows=list(csv.reader(io.StringIO(r["csv"],newline=""),strict=True));assert rows[0]==["kind","key","value","weight","retained_weight"];result={"bins":[]}
    for k,field,v,w,t in rows[1:]:
        assert not any(x.startswith(("=","+","-","@")) for x in (k,field,v,w,t))
        if k=="field":result[field]=int(v[2:]) if v.startswith("i:") else v[2:]
        else:result["bins"].append({"value":field[2:],"weight":w[2:],"retained_weight":t[2:]})
    return result
fixtures=[([(0,1),(10,2),(100,1)],"1/4","30","10","10"), ([(0,1),(10,2),(100,1)],"1/8","30","70/3","30"),([("-1/3","1/2"),("1/3","1/2")],"1/4","0","0","0"), ([(7,1),(99,0)],"499999/1000000","7","7","7")]
positive=negative=0;results=[]
for mode in ("cli","stdio"):
    local=[]
    for rows,t,m,tm,wm in fixtures:
        a=arg(rows,t);r=call(T,a,mode);positive+=1
        assert (r["mean"],r["trimmed_mean"],r["winsorized_mean"])==(m,tm,wm);assert r["input_sha256"]==hashlib.sha256(a["json_text"].encode()).hexdigest()
        c=call(C,a,mode);positive+=1;assert decode(c)==r;local.append((r,c))
    for name in (T,C):
        for bad in (arg([(1,0)],"0"),arg([(1,1)],"1/2"),arg([("1/0",1)],"0"),{"json_text":" "*65537},{"json_text":"{}","extra":True},{"json_text":'{"trim_each_tail":"0","trim_each_tail":"0","observations":[]}'}):
            call(name,bad,mode,True);negative+=1
    results.append(local)
assert results[0]==results[1]
print(json.dumps({"fixed_methods":136,"new_methods":2,"positive_transport_calls":positive,"refusals":negative,"exact_cli_stdio_parity":True,"typed_csv_roundtrip":True}))
