"""Verify three newly integrated fixed literal methods through local CLI and stdio."""
import csv,io,json,pathlib,subprocess,sys
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(n,a,m,refused=False):
    if m=="cli":
        p=subprocess.run(BASE+["call",n],input=json.dumps(a),text=True,capture_output=True,timeout=15)
        if refused:assert p.returncode!=0 and not p.stdout;return
        assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    qs=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":n,"arguments":a}}]
    p=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in qs),text=True,capture_output=True,timeout=15,check=True)
    i,z=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="84.0.0"
    if refused:assert z["error"]["code"]==-32602;return
    return json.loads(z["result"]["content"][0]["text"])
O="research.abstract_order_compare";S="media.silent_cue_lanes";D="science.observed_interval_depth"
def claim(s,scope,c):return {"source":s,"work":"Abstract","scope":scope,"contributors":c}
def order(a,b):return {"left":a,"right":b}
def check_order(r,status,inv):assert r["status"]==status and r["inversions"]==inv
def cue(i,s,e):return {"id":i,"start":s,"end":e,"text":"Original silent cue"}
def lanes(rows):return {"duration_frames":12,"cues":rows}
def check_lanes(r,count):
    assert r["lane_count"]==count
    rd=list(csv.DictReader(io.StringIO(r["timing_csv"])))
    assert [(x["id"],int(x["lane"])) for x in rd]==[(x["id"],x["lane"]) for x in r["assignments"]]
def row(i,s,e,u,v):return {"id":i,"series":"Synthetic","start":s,"end":e,"unit":u,"depth":v}
def depth(rows):return {"start_second":0,"end_second":24,"series":"Synthetic","intervals":rows}
def check_depth(r,observed,null,gap,value,zeros):
    assert (r["observed_seconds"],r["null_seconds"],r["gap_seconds"],r["known_depth_mm"],r["zero_intervals"])==(observed,null,gap,value,zeros)
cases=[
(O,order(claim("L","complete",["A","B"]),claim("R","partial",["B","A"])),check_order,("literal_disagreement",1)),
(O,order(claim("L","complete",["A","B"]),claim("R","partial",["B"])),check_order,("compatible_partial_claims",0)),
(O,order(claim("L","unknown",None),claim("R","partial",["B"])),check_order,("unknown",None)),
(S,lanes([cue("A",0,6),cue("B",2,8),cue("C",6,12)]),check_lanes,(2,)),
(S,lanes([cue("A",0,4),cue("B",4,12)]),check_lanes,(1,)),
(S,lanes([]),check_lanes,(0,)),
(D,depth([row("A",0,4,"in","1"),row("B",4,8,"mm","0"),row("C",8,12,"mm",None)]),check_depth,(8,4,12,"127/5",1)),
(D,depth([row("A",0,24,"mm","0")]),check_depth,(24,0,0,"0",1)),
(D,depth([]),check_depth,(0,0,24,None,0))]
bad=[(O,order(claim("L","complete",["A","A"]),claim("R","partial",[]))),(O,order(claim("L","unknown",[]),claim("R","partial",[]))),
(S,lanes([cue("A",1,1)])),(S,lanes([cue("A",0,1),cue("A",1,2)])),
(D,depth([row("A",0,6,"mm","1"),row("B",5,9,"mm","2")])),(D,depth([row("A",0,24,"mm","-1")]))]
results=[];pos=neg=0
for mode in ("cli","stdio"):
    local=[]
    for n,a,f,args in cases:
        r=call(n,a,mode);f(r,*args);local.append(r);pos+=1
    for n,a in bad:call(n,a,mode,True);neg+=1
    results.append(local)
assert results[0]==results[1]
print(json.dumps({"fixed_methods":150,"new_methods":3,"positive_transport_calls":pos,"refusals":neg,"cli_stdio_exact_parity":True,"scope":"Abstract labels, original silent metadata, supplied synthetic depths only."}))

