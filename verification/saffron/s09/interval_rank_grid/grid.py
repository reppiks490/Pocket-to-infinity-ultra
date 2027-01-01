"""Independent literal maximum-grid reference for interval-rank CSV."""
import csv,io,json,hashlib
from rank_csv import export,read_rows
FIELDS=("kind","id","detail","present","raw","state","low","high","rank_min","rank_max","certain_lower","possible_lower","possible_ties","certain_ties","fraction_min","fraction_max","outward_min","outward_max","certified","full_available")
def data():
    ids=[f"x{i:02}" for i in range(64)]
    return {"declared":ids,"items":{k:["0","1"] for k in ids},"places":2,"mode":"half_even"}
def expected():
    def row(**v):return [v.get(k) for k in FIELDS]
    meta=[("declared_count",64),("observed_count",64),("unavailable_count",0),("complete",True),("places",2),("mode","half_even"),("scope","observed-subset marginal competition rank only; full declared rank unavailable if any interval is missing or invalid")]
    meta.extend(("state_"+k,64 if k=="observed" else 0) for k in ("absent","null","blank","invalid","observed"))
    rows=[row(kind="summary",id=k,detail=v) for k,v in meta]
    for i in range(64):
        rows.append(row(kind="record",id=f"x{i:02}",present=True,raw=["0","1"],state="observed",low="0",high="1",rank_min=1,rank_max=64,certain_lower=0,possible_lower=63,possible_ties=63,certain_ties=0,fraction_min="0",fraction_max="1",outward_min="0.00",outward_max="1.00",certified=None,full_available=True))
    return rows
def compare(actual,want):
    assert len(actual)==len(want)
    n=0
    for a,b in zip(actual,want):
        assert len(a)==len(b)==20
        for x,y in zip(a,b):
            assert type(x) is type(y) and x==y,(x,y)
            n+=1
    return n
def main():
    text=export(data());raw=list(csv.reader(io.StringIO(text,newline="")))
    assert tuple(raw[0])==FIELDS
    actual=[[json.loads(x) for x in row] for row in raw[1:]]
    want=expected();count=compare(actual,want)
    assert [[r[k] for k in FIELDS] for r in read_rows(text)]==want
    mutations=0
    for i,j,v in [(12,9,63),(13,3,1),(14,18,"0.00")]:
        m=[row[:] for row in actual];m[i][j]=v
        try:compare(m,want)
        except AssertionError:mutations+=1
        else:raise AssertionError("undetected mutation")
    assert export(data())==text
    print(json.dumps({"rows":len(actual),"columns":20,"typed_positions":count,"mismatches":0,"mutations_rejected":mutations,"csv_bytes":len(text.encode()),"csv_sha256":hashlib.sha256(text.encode()).hexdigest(),"limitations":"Synthetic exact-format and semantic-grid comparison; actual Office and live host NOT_RUN. Marginal abstract rank only."},sort_keys=True,indent=2))
if __name__=="__main__":main()
