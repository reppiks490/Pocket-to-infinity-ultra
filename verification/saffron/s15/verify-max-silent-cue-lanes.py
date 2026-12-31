"""Independent brute lane scan and endpoint peak for bounded original silent cue metadata."""
import csv,hashlib,io,json,pathlib,sys
root=pathlib.Path(sys.argv[1]);pin="9ce23e8f2b80b513095eab9a839c3e77736d17aad9517f768d37e8c1bbc42695"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"silent_cue_lanes.py").read_bytes())==pin
sys.path.insert(0,str(root))
from silent_cue_lanes import pack
def digest(x):return sha(json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode())
def cue(i,s,e):return {"id":f"C{i:03d}","start":s,"end":e,"text":("Aé中🟦\n"*205)[:1024]}
cases=[
 ("nested",[cue(i,i,1000000-i) for i in range(512)]),
 ("touching",[cue(i,i*1953,(i+1)*1953) for i in range(512)]),
 ("batched_mixed",[cue(i,(i//16)*30000+(i%4)*1000,(i//16)*30000+(i%4)*1000+1000+(i%7)*1500) for i in range(512)])
]
results=[]
for name,rows in cases:
    raw={"duration_frames":1000000,"cues":rows[::-1]}
    got=pack(raw)
    # Independent full linear scan of occupied lane endpoints, no heap.
    ends=[];expected=[]
    for x in sorted(rows,key=lambda x:(x["start"],x["end"],x["id"])):
        found=next((i for i,e in enumerate(ends) if e<=x["start"]),len(ends))
        if found==len(ends):ends.append(x["end"])
        else:ends[found]=x["end"]
        expected.append({**x,"lane":found+1})
    peak=max(sum(x["start"]<=t<x["end"] for x in rows) for t in {x["start"] for x in rows})
    assert got["assignments"]==expected and got["lane_count"]==peak==len(ends)
    records=list(csv.reader(io.StringIO(got["timing_csv"]),strict=True))
    assert records[0]==["id","start_frame","end_frame_exclusive","lane"]
    assert records[1:]==[[str(x[k]) for k in ("id","start","end","lane")] for x in expected]
    assert got==pack({"duration_frames":1000000,"cues":rows})
    altered=[dict(x) for x in got["assignments"]];altered[-1]["lane"]+=1;assert altered!=expected
    results.append({"case":name,"input_sha256":digest(raw),"result_sha256":digest(got),"peak":peak,"cue_count":len(rows),"literal_characters":sum(len(x["text"]) for x in rows),"csv_rows":len(records)-1,"exact_assignment":True,"altered_lane_detected":True})
rejections=0
for bad in [{"duration_frames":1000000,"cues":cases[0][1]+[cue(512,0,1)]},{"duration_frames":1000000,"cues":[{**cue(0,0,1),"text":"A"*1025}]}]:
    try:pack(bad)
    except ValueError:rejections+=1
    else:raise AssertionError("invalid input accepted")
print(json.dumps({"source_ref":"de50596c0a6d66754c0e423fecac85aefb1354a7","source_sha256":pin,"scope":"actual isolated metadata only; no audio/video, caption renderer or host","python":sys.version.split()[0],"results":results,"refusals":rejections},sort_keys=True,indent=2))
