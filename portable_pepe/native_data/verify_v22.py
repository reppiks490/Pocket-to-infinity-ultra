"""Exact native ordinary paired unit and coverage transport proof."""
import json,pathlib,subprocess,sys
from fractions import Fraction as F
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(n,a,m,refused=False):
    if m=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=30)
        if refused:assert p.returncode!=0 and not p.stdout;return
        assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=30,check=True)
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="49.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
S="science.paired_ordinary_unit_compare";C="science.paired_unit_coverage"
def q(v,u):return dict(value=v,unit=u)
def a(d,b,bu,c,cu):return dict(dimension=d,before=q(b,bu),after=q(c,cu))
cases=[(a("length","1","in","25.4","mm"),F(0),True),(a("temperature_absolute","32","degF","33","degF"),F(5,9),False),(a("temperature_absolute","-459.67","degF","0","K"),F(0),True),(a("duration","1.0000000000000001","s","1","s"),-F("0.0000000000000001"),False),(a("mass","1","kg","2500","g"),F("1.5"),True)]
p=[{"id":"A","before":q("32","degF"),"after":q("33","degF")},{"id":"B","before":q("0","degC"),"after":q("273.15","K")},{"id":"C","before":q("0","K")},{"id":"D","before":None,"after":q("0","K")},{"id":"E","before":{"value":"1"}},{"id":"F","before":q("0","dC"),"after":q("1","K")}]
a0={"dimension":"temperature_absolute","pairs":p}
a1={"dimension":"length","pairs":[{"id":f"R{i:03}","before":q("1","in"),"after":q("25.4","mm")} for i in range(500)]}
a2={"dimension":"length","pairs":[]}
badS=[a("length","1","kg","0","m"),a("temperature_absolute","-1","K","0","K"),a("temperature_difference","1","degF","1","dK"),a("length","1e3","m","1","m"),a("length","1"*49,"m","0","m")]
badC=[dict(a0,pairs=[{"id":"A"},{"id":"A"}]),dict(a0,pairs=[{"id":"bad id"}]),dict(a0,pairs=[{"id":"A","extra":1}]),dict(a1,pairs=a1["pairs"]+[{"id":"EXTRA"}]),dict(a0,dimension="bad")]
pos=neg=0;reports=[]
for m in ("cli","stdio"):
    got=[]
    for args,delta,eligible in cases:
        r=call(S,args,m);assert F(r["delta_exact"])==delta and r["decimal_pair_eligible"] is eligible
        got.append(r);pos+=1
    for args in (a0,a1,a2,dict(a0,pairs=list(reversed(p)))):
        r=call(C,args,m);assert len(r["rows"])==len(args["pairs"]) and len(json.dumps(r,ensure_ascii=True,separators=(",",":")).encode())<=524288
        got.append(r);pos+=1
    r=got[5];assert r["summary"]["comparable_fraction"]=="1/3" and r["summary"]["decimal_eligible_fraction"]=="1/6" and F(r["summary"]["delta_sum_exact"])==F(5,9)
    assert [z["before_state"] for z in r["rows"]]==["valid","valid","valid","reported_null","missing_field","invalid"]
    assert got[6]["summary"]["comparable_fraction"]=="1" and got[6]["summary"]["delta_sum_exact"]=="0"
    assert got[7]["summary"]["delta_sum_exact"] is None and got[5]==got[8]
    for bad in badS:call(S,bad,m,True);neg+=1
    for bad in badC:call(C,bad,m,True);neg+=1
    reports.append(got)
assert reports[0]==reports[1]
print(json.dumps({"fixed_methods":114,"new_methods":2,"positive_transport_calls":pos,"refusals":neg,"exact_cli_stdio_parity":True,"max_pairs":500,"result_cap_bytes":524288}))
