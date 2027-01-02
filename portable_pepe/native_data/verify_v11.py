"""Fixed native v11 isolated transport acceptance, original synthetic inputs only."""
import json,subprocess,sys,pathlib,hashlib
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def call(name,args,mode,refuse=False):
    if mode=="cli":
        r=subprocess.run(BASE+["call",name],input=json.dumps(args),text=True,capture_output=True,timeout=10)
        if refuse:
            assert r.returncode!=0 and not r.stdout
            return
        assert r.returncode==0,r.stderr
        return json.loads(r.stdout)
    q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":args}}]
    r=subprocess.run(BASE+["mcp"],input="".join(json.dumps(x)+"\n" for x in q),text=True,capture_output=True,timeout=10,check=True)
    i,z=map(json.loads,r.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="68.0.0"
    if refuse:
        assert z["error"]["code"]==-32602
        return
    return json.loads(z["result"]["content"][0]["text"])
def check(name,a,mode):
    raw=json.dumps(a,ensure_ascii=False,separators=(",",":"))
    r=call(name,{"json_text":raw},mode)
    assert r["input_sha256"]==hashlib.sha256(raw.encode()).hexdigest()
    return r
S="math.decimal_sum_diagnostic";W="math.weighted_mean_influence";O="calendar.explicit_offset_overlap";G="design.rgba_grid_audit";C="media.silent_cue_coverage";R="science.exact_rate_duration"
sm={"values":["10000000000000000","1","-10000000000000000"],"tolerance":"0"}
lost={"values":["10000000000000001","-10000000000000000"],"tolerance":"0"}
weighted={"observations":[{"id":"A","value":"10","weight":"1"},{"id":"B","value":"20","weight":"3"}]}
offset={"a":{"start":"2024-11-03T01:00:00-05:00","end":"2024-11-03T01:00:00-06:00"},"b":{"start":"2024-11-03T06:30:00Z","end":"2024-11-03T07:30:00Z"}}
grid={"width":2,"height":2,"pixels":["#00000000","#FF000080","#00000000","#0000FFFF"]}
cues={"frames":48000,"sample_rate":48000,"cues":[{"id":"a","start_frame":0,"end_frame":24000},{"id":"b","start_frame":12000,"end_frame":36000}]}
rates={"segments":[{"rate":"36","rate_unit":"km/h","duration":"30","duration_unit":"min"},{"rate":"5","rate_unit":"m/s","duration":"10","duration_unit":"s"}]}
pos=neg=0;prior=None
for mode in ("cli","stdio"):
    a=check(S,sm,mode);pos+=1
    assert a["exact_sum"]=="1" and a["naive"]["value"]==0 and a["compensated"]["value"]==1
    b=check(S,lost,mode);pos+=1
    assert b["exact_binary_input_sum"]=="0" and b["input_representation_error"]=="1"
    c=check(W,weighted,mode);pos+=1
    assert c["weighted_mean"]=="35/2" and c["most_influential_ids"]==["B"]
    d=check(O,offset,mode);pos+=1
    assert d["a"]["elapsed_seconds"]==3600 and d["a"]["wall_label_difference_seconds"]==0 and d["intersection_seconds"]==1800
    e=check(G,grid,mode);pos+=1
    assert e["alpha_counts"]=={"transparent":2,"partial":1,"opaque":1} and e["opaque_bounds"]==[1,1,2,2]
    f=check(C,cues,mode);pos+=1
    assert (f["covered_frames"],f["overlap_frames"],f["uncovered_frames"])==(36000,12000,12000)
    assert f["covered_seconds"]=="3/4"
    g=check(R,rates,mode);pos+=1
    assert g["total_quantity"]=="18050" and g["total_seconds"]=="1810"
    # Composition: this known rate receipt has integral canonical values; weighted mean must equal the direct rate receipt.
    h=check(W,{"observations":[{"id":str(i),"value":x["rate_per_second"],"weight":x["seconds"]} for i,x in enumerate(g["segments"])]},mode);pos+=1
    assert h["weighted_mean"]==g["mean_rate_per_second"]
    result=[a,b,c,d,e,f,g,h]
    if prior is not None:assert result==prior
    prior=result
    for name,bad in [
        (S,{"values":["NaN"],"tolerance":"0"}),(S,{"values":["1"],"tolerance":"-1"}),
        (W,{"observations":[{"id":"A","value":"10","weight":"0"}]}),
        (O,{"a":dict(offset["a"],start="2024-11-03T01:00:00-00:00"),"b":offset["b"]}),
        (G,dict(grid,pixels=["#000000"]*4)),
        (C,dict(cues,sample_rate=0)),
        (R,{"segments":[rates["segments"][0],dict(rates["segments"][1],rate_unit="L/min")]}),
        (R,{"segments":[dict(rates["segments"][0],duration="0")]}),
    ]:
        call(name,{"json_text":json.dumps(bad)},mode,True);neg+=1
print(json.dumps({"fixed_methods":134,"new_methods":6,"positive_transport_calls":pos,"refusals":neg,"composition":True,"scope":"local CLI and stdio only"}))
