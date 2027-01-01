"""Separate declared unknown labels from uncovered abstract intervals."""
import json,sys
from fractions import Fraction as F
from category_partition import parse,load,domain,partition,ID
from category_length_display import evaluate as display
STATES=("uncovered","absent","null","blank","invalid","observed")
def side(v,lo,hi,name):
    if not isinstance(v,list) or len(v)>32:raise ValueError("0–32 intervals")
    records=[]
    for r in v:
        if not isinstance(r,dict) or not {"start","end"}<=set(r) or set(r)-{"start","end","label"}:raise ValueError("interval schema")
        a,b=map(parse,(r["start"],r["end"]))
        if not lo<=a<b<=hi:raise ValueError("interval bounds")
        raw=r.get("label")
        if "label" not in r:s="absent"
        elif raw is None:s="null"
        elif isinstance(raw,str) and not raw.strip():s="blank"
        elif isinstance(raw,str) and ID.fullmatch(raw):s="observed"
        else:s="invalid"
        records.append(dict(side=name,start=str(a),end=str(b),present="label" in r,raw_label=raw,state=s,label=raw if s=="observed" else None))
    records.sort(key=lambda x:F(x["start"]))
    if any(F(u["end"])>F(w["start"]) for u,w in zip(records,records[1:])):raise ValueError("same-side overlap")
    return records
def sparse(d):
    if not isinstance(d,dict) or set(d)!={"domain","left","right","places","mode"}:raise ValueError("schema")
    p,m=d["places"],d["mode"]
    if type(p)is not int or not 0<=p<=12 or m not in ("half_even","half_up"):raise ValueError("display policy")
    lo,hi=domain(d["domain"]);a=side(d["left"],lo,hi,"left");b=side(d["right"],lo,hi,"right")
    def pairs(rs):return [(F(x["start"]),F(x["end"]),x["label"]) for x in rs]
    r=partition(lo,hi,pairs(a),pairs(b))
    counts={s:dict.fromkeys(STATES,0) for s in ("left","right")}
    widths={s:dict.fromkeys(STATES,F(0)) for s in ("left","right")}
    for s,rows in (("left",a),("right",b)):
        for x in rows:counts[s][x["state"]]+=1
        for row in r["segments"]:
            q=F(row["start"]);state=next((x["state"] for x in rows if F(x["start"])<=q<F(x["end"])),"uncovered")
            row[s+"_state"]=state;widths[s][state]+=F(row["length"])
            if state=="uncovered":counts[s][state]+=1
    rounded=None;status="exact"
    try:rounded=display({"categories":r["categories"],"places":p,"mode":m})
    except ValueError:status="refused_exact_length_outside_display_input_bound"
    return {**r,"input_records":a+b,"state_counts":counts,"state_lengths":{s:{k:str(v) for k,v in q.items()} for s,q in widths.items()},"display_status":status,"display":rounded,"places":p,"mode":m,"scope":"Abstract half-open labels; unknown and uncovered remain distinct. Exact partition is preserved even when bounded display refuses. Uncovered count is atomic partition segments, other counts are supplied interval records."}
def main():
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
