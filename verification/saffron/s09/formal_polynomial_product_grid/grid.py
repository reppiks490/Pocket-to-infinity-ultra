"""Independent exact maximum-grid reference for formal polynomial CSV."""
import csv,io,json,hashlib
from product_csv import export,read_rows
FIELDS=("kind","side","degree","detail","present","raw","state","exact","required_terms","observed_terms","missing_terms","known_sum","complete","full_exact","display","residual")
def fixture():
    s={"length":32,"values":{str(i):"1" for i in range(32)}}
    return {"left":s,"right":s,"places":2,"mode":"half_even"}
def expected():
    def row(**kw):return [kw.get(k) for k in FIELDS]
    meta=[("left_length",32),("right_length",32),("coefficient_count",63),("complete",True),("complete_coefficient_count",63),("required_terms",1024),("observed_terms",1024),("places",2),("mode","half_even"),("full_degree",62),("scope","Known sums use only product terms with both coefficients observed; no missing coefficient inferred zero; full coefficient only if all pairs observed.")]
    r=[row(kind="summary",side=k,detail=v) for k,v in meta]
    for side in ("left","right"):
        for state in ("absent","null","blank","invalid","observed"):r.append(row(kind="state_count",side=side,state=state,detail=32 if state=="observed" else 0))
    for side in ("left","right"):
        for i in range(32):r.append(row(kind="input",side=side,degree=i,present=True,raw="1",state="observed",exact="1"))
    for k in range(63):
        n=min(k+1,63-k,32)
        r.append(row(kind="coefficient",degree=k,required_terms=n,observed_terms=n,missing_terms=0,known_sum=str(n),complete=True,full_exact=str(n),display=f"{n}.00",residual="0"))
    return r
def compare(a,b):
    assert len(a)==len(b)==148
    checks=0
    for r,s in zip(a,b):
        assert len(r)==len(s)==16
        for x,y in zip(r,s):
            assert type(x) is type(y) and x==y,(x,y)
            checks+=1
    return checks
def main():
    text=export(fixture());raw=list(csv.reader(io.StringIO(text,newline="")))
    assert tuple(raw[0])==FIELDS
    a=[[json.loads(x) for x in r] for r in raw[1:]];b=expected();checks=compare(a,b)
    compare([[r[k] for k in FIELDS] for r in read_rows(text)],b)
    rejected=0
    for i,j,v in [(21,4,1),(85,9,0),(147,15,"1")]:
        c=[r[:] for r in a];c[i][j]=v
        try:compare(c,b)
        except AssertionError:rejected+=1
        else:raise AssertionError("mutation not detected")
    assert export(fixture())==text
    print(json.dumps({"rows":148,"columns":16,"typed_positions":checks,"mutations_rejected":rejected,"mismatches":0,"csv_bytes":len(text.encode()),"csv_sha256":hashlib.sha256(text.encode()).hexdigest(),"scope":"Formal abstract coefficients, no Office or installed host execution."},sort_keys=True,indent=2))
if __name__=="__main__":main()
