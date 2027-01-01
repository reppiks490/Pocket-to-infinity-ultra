"""Independent literal maximum typed category partition CSV audit."""
import csv,io,json,hashlib
from pathlib import Path
from category_csv import export,read_rows
FIELDS=("kind","side","id","detail","start","end","length","present","raw_label","state","label","left","right","left_state","right_state","category","count","display","independent_display","residual","received_remainder")
def main():
    a={"domain":["0","129"],"left":[dict(start=str(4*i+1),end=str(4*i+2),label="a") for i in range(32)],"right":[dict(start=str(4*i+3),end=str(4*i+4),label="b") for i in range(32)],"places":2,"mode":"half_even"}
    expected=[]
    meta=[("domain",["0","129"]),("domain_length","129"),("joint_known_length","0"),("match_fraction_given_joint",None),("display_status","exact"),("places",2),("mode","half_even"),("scope","Abstract half-open labels; unknown and uncovered remain distinct. Exact partition is preserved even when bounded display refuses. Uncovered count is atomic partition segments, other counts are supplied interval records."),("display_summary",dict(total="129",total_display="129.00",independent_sum_display="129.00",places=2,mode="half_even",scope="Conserved rounded display of supplied disjoint abstract category lengths; exact lengths unchanged. No inferred or physical quantities."))]
    for k,v in meta:expected.append(dict(kind="summary",id=k,detail=v))
    for k,n in (("both_match",0),("both_differ",0),("left_only",32),("right_only",32),("neither",65)):
        expected.append(dict(kind="category",id=k,length=str(n),display=f"{n}.00",independent_display=f"{n}.00",residual="0",received_remainder=False))
    for side in ("left","right"):
        for k in ("uncovered","absent","null","blank","invalid","observed"):
            n=97 if k=="uncovered" else 32 if k=="observed" else 0
            expected.append(dict(kind="state",side=side,state=k,length=str(n),count=n))
    for side,off,label in (("left",1,"a"),("right",3,"b")):
        for i in range(32):expected.append(dict(kind="record",side=side,start=str(4*i+off),end=str(4*i+off+1),present=True,raw_label=label,state="observed",label=label))
    for i in range(129):
        l="a" if i%4==1 else None;rr="b" if i%4==3 else None
        expected.append(dict(kind="atomic",start=str(i),end=str(i+1),length="1",left=l,right=rr,left_state="observed" if l else "uncovered",right_state="observed" if rr else "uncovered",category="left_only" if l else "right_only" if rr else "neither"))
    raw=export(a);assert raw==export(a)
    grid=list(csv.reader(io.StringIO(raw,newline="")));assert tuple(grid[0])==FIELDS
    target=[[json.dumps(r.get(k),ensure_ascii=True,sort_keys=True,separators=(",",":")) for k in FIELDS] for r in expected]
    assert grid[1:]==target and len(target)==219
    assert len(read_rows(raw))==219
    refused=0
    for v in (raw.replace("kind,","wrong,",1),raw.replace("null","NaN",1),raw+"x\r\n"):
        try:read_rows(v)
        except ValueError:refused+=1
    assert refused==3
    mutant=[r[:] for r in target];mutant[-1][15]='"both_match"';assert mutant!=grid[1:]
    return dict(rows=219,columns=21,exact_cells=4599,shape_refusals=refused,wrong_value_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path("category_csv.py").read_bytes()).hexdigest(),scope="Independent literal maximum synthetic abstract category table, no spreadsheet or installed host proof")
if __name__=="__main__":print(json.dumps(main(),sort_keys=True,indent=2))
