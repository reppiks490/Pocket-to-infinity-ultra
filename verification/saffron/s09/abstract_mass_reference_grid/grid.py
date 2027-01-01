"""Independent maximum-grid exact typed reference for abstract mass tables."""
import csv,io,json,hashlib
from mass_csv import export,read_rows
FIELDS=("kind","row","column","detail","present","raw","state","required","observed","known_subtotal","full_total","mass","reference","difference","mass_display","mass_residual","reference_display","reference_residual","difference_display","difference_residual","available")
def fixture():
    ids=[str(i) for i in range(8)]
    return dict(rows=ids,columns=ids,values={i:{j:"1" for j in ids} for i in ids},places=2,mode="half_even")
def expected():
    def row(**kw):return [kw.get(k) for k in FIELDS]
    meta=[("declared",64),("observed",64),("unavailable",0),("complete",True),("known_subtotal","64"),("full_total","64"),("reference_status","defined"),("normalized_half_l1","0"),("places",2),("mode","half_even"),("scope","Reference computed only from complete declared synthetic mass table with positive total; observed subtotal is not a full total; no imputation.")]
    out=[row(kind="summary",row=k,detail=v) for k,v in meta]
    out.extend(row(kind="state_count",state=s,detail=64 if s=="observed" else 0) for s in ("absent","null","blank","invalid","observed"))
    for axis in ("row","column"):
        for k in range(8):out.append(row(kind="marginal",**{axis:str(k)},required=8,observed=8,known_subtotal="8",full_total="8",available=True))
    for i in range(8):
        for j in range(8):out.append(row(kind="cell",row=str(i),column=str(j),present=True,raw="1",state="observed",mass="1",reference="1",difference="0",mass_display="1.00",mass_residual="0",reference_display="1.00",reference_residual="0",difference_display="0.00",difference_residual="0",available=True))
    return out
def compare(a,b):
    assert len(a)==len(b)==96;checks=0
    for x,y in zip(a,b):
        assert len(x)==len(y)==21
        for v,w in zip(x,y):assert type(v)is type(w) and v==w,(v,w);checks+=1
    return checks
def main():
    s=export(fixture());raw=list(csv.reader(io.StringIO(s,newline="")))
    assert tuple(raw[0])==FIELDS
    a=[[json.loads(v) for v in r] for r in raw[1:]];b=expected();n=compare(a,b)
    compare([[r[k] for k in FIELDS] for r in read_rows(s)],b)
    mutations=0
    for i,j,v in ((32,4,1),(16,9,"7"),(95,12,"0")):
        c=[r[:] for r in a];c[i][j]=v
        try:compare(c,b)
        except AssertionError:mutations+=1
        else:raise AssertionError("mutation undetected")
    assert s==export(fixture())
    print(json.dumps({"rows":96,"columns":21,"typed_positions":n,"mutations_rejected":mutations,"mismatches":0,"csv_bytes":len(s.encode()),"csv_sha256":hashlib.sha256(s.encode()).hexdigest(),"scope":"Synthetic abstract mass table; no actual Office or installed host execution."},sort_keys=True,indent=2))
if __name__=="__main__":main()
