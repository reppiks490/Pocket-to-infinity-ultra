"""Independent ordinary native v19 workload on fixed synthetic data."""
import json,subprocess,sys,time,pathlib,hashlib,datetime,math,xml.etree.ElementTree as ET
BASE=[sys.executable,"-I","-B",str(pathlib.Path(__file__).with_name("native_data.py"))]
def invoke(name,a,mode,refuse=False):
    t=time.perf_counter()
    if mode=="CLI":
        p=subprocess.run(BASE+["call",name],text=True,input=json.dumps(a),capture_output=True,timeout=45)
        if refuse:assert p.returncode!=0 and not p.stdout;return None,round((time.perf_counter()-t)*1000,2)
        assert p.returncode==0,p.stderr;r=json.loads(p.stdout)
    else:
        q=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":name,"arguments":a}}]
        p=subprocess.run(BASE+["mcp"],text=True,input="".join(json.dumps(x)+"\n" for x in q),capture_output=True,timeout=45,check=True)
        i,o=map(json.loads,p.stdout.splitlines());assert i["result"]["serverInfo"]["version"]=="19.0.0"
        if refuse:assert o["error"]["code"]==-32602;return None,round((time.perf_counter()-t)*1000,2)
        r=json.loads(o["result"]["content"][0]["text"])
    return r,round((time.perf_counter()-t)*1000,2)
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
rows=[{"id":f"P{i}","before":100+i,"after":100+i+(2 if i%2 else -2)} for i in range(500)]
sources=[{"id":"S","title":"Synthetic notes","pages":[{"page":i,"text":("x "*4000)+f"Unique token {i:02} ends."} for i in range(1,20)]}]
claims=[{"id":f"C{i}","source_id":"S","claim":"Literal comparison","quote":f"Unique token {i:02} ends."} for i in range(1,20)]
plan={"start":"2026-12-31","holidays":["2027-01-01"],"tasks":[{"id":f"T{i:02}","title":f"Task {i}","owner":"Example","days":2,"depends":[]} for i in range(40)]}
book={"title":"255-page original","pages":255,"records":[{"page":i,"text":"🐸" if i%3 else None,"sha256":digest("🐸") if i%3 else None} for i in range(1,256) if i%5]}
report={"title":"Synthetic audit","question":"Compare matched samples","metric":"value","unit":"units","rows":rows[:200],"plan":plan,"sources":sources,"claims":claims}
cases=[("study.paired_measurements",{"rows":rows}),("study.literal_page_evidence",{"sources":sources,"claims":claims}),("study.owner_workday_schedule",plan),("study.assess_report",report),("doc.logical_booklet_coverage",book)]
bad=[(cases[0][0],{"rows":rows+[rows[0]]}),(cases[1][0],{"sources":sources,"claims":claims+[claims[0]]}),(cases[2][0],{**plan,"tasks":[{**plan["tasks"][0],"depends":["T99"]}]+plan["tasks"][1:]}),(cases[3][0],{**report,"rows":[rows[0]]}),(cases[4][0],{**book,"records":[{"page":1,"text":"a","sha256":"0"*64}]})]
results={};parity=[]
for mode in ("CLI","stdio"):
    observed=[];metrics=[]
    for name,a in cases:
        r,ms=invoke(name,a,mode);observed.append(r);metrics.append({"name":name,"elapsed_ms":ms,"result_bytes":len(json.dumps(r,ensure_ascii=True).encode())})
    st,ev,pl,rep,bk=observed
    assert st["n"]==500 and st["mean_delta"]==0 and st["sign_p"]==1 and st["increased"]==250 and st["decreased"]==250
    assert math.isclose(st["sd_delta"],math.sqrt(2000/499),rel_tol=1e-12)
    assert [x["page"] for x in ev["evidence"]]==list(range(1,20)) and all(x["status"]=="exact" and x["start"]==8000 for x in ev["evidence"])
    sched=pl["schedule"];assert sched["workdays"]==80 and sched["lower_bound_days"]==80
    d=datetime.date(2026,12,31);days=[]
    while len(days)<80:
        if d.weekday()<5 and d.isoformat() not in plan["holidays"]:days.append(d.isoformat())
        d+=datetime.timedelta(days=1)
    assert [(x["start"],x["finish"]) for x in sched["tasks"]]==list(zip(days[::2],days[1::2]))
    assert ET.fromstring(pl["svg"]).tag.endswith("svg") and ET.fromstring(pl["drawio"]).tag=="mxfile"
    assert rep["study"]["stats"]["mean_delta"]==0 and rep["study"]["plan"]==sched and rep["study"]["evidence"]==ev["evidence"]
    assert bk["summary"]["original_pages"]==255 and bk["summary"]["supplied_records"]==204 and bk["summary"]["padding"]==1
    assert bk["summary"]["non_null_fraction"]=="8/15" and len(bk["slots"])==256
    for name,a in bad:invoke(name,a,mode,True)
    results[mode]=metrics;parity.append(observed)
assert parity[0]==parity[1]
print(json.dumps({"source":"e4f65bcca2fcf5bfb1add9b46f44df20507cdfdc","positive_calls":10,"expected_refusals":10,"exact_parity":True,"observed":results,"limits":"Synthetic ordinary local measurements, process startup included; no model or installed-host claims."},indent=2))
