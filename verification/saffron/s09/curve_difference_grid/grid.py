"""Independent literal maximum CSV projection reference."""
import csv,io,json,hashlib
from pathlib import Path
from difference_csv import export,read_rows
FIELDS=("kind","side","detail","present","raw_y","state","x","y","start","end","difference_start","difference_end","signed_area","absolute_area","interior_crossing","signed_display","absolute_display","signed_residual","absolute_residual","display","available")
def cell(n):return {"display":f"{n}.00","display_minus_exact":"0"}
def main():
    obj={"left":[{"x":str(2*i),"y":"1"} for i in range(32)],"right":[{"x":str(2*i+1),"y":"0"} for i in range(32)],"places":2,"mode":"half_even"}
    expected=[]
    meta=[("declared_overlap_status","interval"),("declared_overlap_start","1"),("declared_overlap_end","62"),("declared_common_length","61"),("known_compared_length","61"),("uncovered_common_length","0"),("complete_interval",True),("point",None),("full_signed_area","61"),("full_absolute_area","61"),("full_mean_absolute_difference","1"),("places",2),("mode","half_even"),("scope","Adjacent valid knot pairs only; no bridging or extrapolation; partial comparison is not complete common-domain area.")]
    for k,v in meta:expected.append(dict(kind="summary",state=k,detail=v))
    rec={k:{"independent_display_sum":"61.00","rounded_exact_total":"61.00","display_sum_minus_rounded_total":"0"} for k in ("signed_area","absolute_area")}
    metrics={k:cell(n) for k,n in (("compared_length",61),("signed_area",61),("absolute_area",61),("mean_absolute_difference",1))}
    for k,v in [("signed_area","61"),("absolute_area","61"),("mean_absolute_difference","1"),("area_reconciliation",rec),("metrics",metrics),("scope","Exact linear interpolation on common continuous supplied abstract intervals only; no extrapolation or physical interpretation.")]:expected.append(dict(kind="known_summary",state=k,detail=v))
    for s in ("left","right"):
        for state in ("absent","null","blank","invalid","observed"):expected.append(dict(kind="state_count",side=s,state=state,detail=32 if state=="observed" else 0))
    for s,offset,y in (("left",0,"1"),("right",1,"0")):
        for i in range(32):expected.append(dict(kind="knot",side=s,x=str(2*i+offset),y=y,raw_y=y,present=True,state="observed",available=True))
    for i in range(1,62):
        display={k:cell(v) for k,v in [("start",i),("end",i+1),("difference_start",1),("difference_end",1),("signed_area",1),("absolute_area",1)]};display["interior_crossing"]=None
        expected.append(dict(kind="comparison",start=str(i),end=str(i+1),difference_start="1",difference_end="1",signed_area="1",absolute_area="1",interior_crossing=None,signed_display="1.00",absolute_display="1.00",signed_residual="0",absolute_residual="0",display=display,available=True))
    raw=export(obj);assert raw==export(obj)
    grid=list(csv.reader(io.StringIO(raw,newline="")));assert tuple(grid[0])==FIELDS
    target=[[json.dumps(r.get(k),ensure_ascii=True,sort_keys=True,separators=(",",":")) for k in FIELDS] for r in expected]
    assert grid[1:]==target and len(target)==155
    parsed=read_rows(raw);assert len(parsed)==155
    refused=0
    for bad in (raw.replace("kind,","bad,",1),raw.replace("null","NaN",1),raw+"x\r\n"):
        try:read_rows(bad)
        except ValueError:refused+=1
    assert refused==3
    # A canonical but wrong cell is detectable by independent literal grid, not the parser.
    mutation=[r[:] for r in target];mutation[-1][13]='"2"';assert mutation!=grid[1:]
    return {"rows":155,"columns":21,"exact_cells":3255,"shape_refusals":refused,"wrong_value_detected":True,"source_sha256":hashlib.sha256(Path("difference_csv.py").read_bytes()).hexdigest(),"max_csv_sha256":hashlib.sha256(raw.encode()).hexdigest(),"scope":"Literal abstract curve synthetic maximum, no spreadsheet or installed runtime evidence"}
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))
