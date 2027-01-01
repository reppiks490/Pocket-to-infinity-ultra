import csv,io,json,hashlib
from fractions import Fraction as F
from rational_csv import export
FIELDS="kind id_or_metric state raw_json exact nearest lower upper error width tie status candidate denominator tolerance_error metric_json".split()
def expected(kind,id,**kw):return [dict(kind=kind,id_or_metric=id,**kw).get(k) for k in FIELDS]
def checked():
    raw=["0","1/2","3/7","-1/8",None,None,"  ",False]
    valid=[]
    items=[]
    for i in range(64):
        j=i%8; k=f"item_{i}"
        x={"id":k}
        if j!=4:x["value"]=raw[j]
        items.append(x)
        if j<4:
            # Enumerate a separate finite set of admissible fractions.
            q=F(raw[j]); options={F(n,d) for d in range(1,8) for n in range(-7,8)}
            lo=max(v for v in options if v<=q);hi=min(v for v in options if v>=q)
            near=min(options,key=lambda v:(abs(v-q),v.denominator,abs(v),v))
            elig=[v for v in options if abs(v-q)<=F("1/100")]
            t=min(elig,key=lambda v:(v.denominator,abs(v-q),abs(v),v)) if elig else None
            kw=dict(state="observed",raw_json=raw[j],exact=str(q),nearest=str(near),lower=str(lo),upper=str(hi),error=str(near-q),width=str(hi-lo),tie=lo!=hi and q-lo==hi-q,
              status="feasible" if t is not None else "infeasible",candidate=str(t) if t is not None else None,denominator=t.denominator if t is not None else None,tolerance_error=str(t-q) if t is not None else None)
        else:kw=dict(state=["absent","null","blank","invalid"][j-4],raw_json=raw[j])
        valid.append(expected("record",k,**kw))
    summary={"declared":64,"observed":32,"coverage":"1/2","max_denominator":7,"declared_tolerance":"1/100","feasible":24,"infeasible":8,"observed_fraction_feasible":"3/4","count_absent":8,"count_null":8,"count_blank":8,"count_invalid":8,"count_observed":32}
    reference=[expected("summary",k,metric_json=v) for k,v in summary.items()]+valid
    encoded=export({"items":items,"max_denominator":7,"tolerance":"1/100"})
    reader=csv.reader(io.StringIO(encoded,newline=""));assert next(reader)==FIELDS
    actual=[[json.loads(c) for c in row] for row in reader]
    assert actual==reference and len(actual)==77
    mutations=[]
    for row,col,value in [(16,5,"0"),(6,15,0),(20,2,"null")]:
        modified=[r.copy() for r in actual];modified[row][col]=value
        assert modified!=reference;mutations.append([row,col])
    return {"records":64,"summary_rows":13,"columns":16,"positions_checked":77*16,"observed":32,"feasible":24,"infeasible":8,"mutated_positions_detected":mutations,"mismatches":0,"csv_sha256":hashlib.sha256(encoded.encode()).hexdigest()}
if __name__=="__main__":print(json.dumps(checked(),sort_keys=True,indent=2))
