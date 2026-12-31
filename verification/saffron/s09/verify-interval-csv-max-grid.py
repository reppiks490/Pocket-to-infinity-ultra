"""Independent full typed CSV grid oracle, max rows and long identifiers."""
import csv,hashlib,io,json,sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from interval_coverage_csv import export_csv,restore_csv
PIN="8d08a703c30bea978f0d8bb143bf7ccdfca080f06c74763006508c9f16dcb224"
assert hashlib.sha256(Path(__file__).with_name("interval_coverage_csv.py").read_bytes()).hexdigest()==PIN
def digest(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def run():
    rows=[];expected=[];cursor=0;counts={"unsampled_gap":0,"reported_null":0,"observed_zero":0,"observed_positive":0};total=Decimal(0);zero=0
    for i in range(1024):
        start=cursor+1+i%3;end=start+1+i%7;ident="I"+str(i).zfill(4)+"a"*43
        typed_id="s:"+ident;u="in" if i%2 else "mm";d=(None,"0","999999999.999999","0.000001")[i%4]
        val=None if d is None else Decimal(d)*(Decimal("25.4") if u=="in" else Decimal(1))
        status="reported_null" if val is None else "observed_zero" if val==0 else "observed_positive"
        counts["unsampled_gap"]+=start-cursor;counts[status]+=end-start
        if val is not None:total+=val;zero+=int(val==0)
        expected.append(["s:segment","n:","n:",f"i:{cursor}",f"i:{start}","s:unsampled_gap","n:","n:","n:","n:"])
        expected.append(["s:segment","n:","n:",f"i:{start}",f"i:{end}","s:"+status,typed_id,"s:"+u,"n:" if d is None else "s:"+d,"n:" if val is None else "s:"+str(Fraction(val))])
        rows.append({"id":ident,"series":"Synthetic","start":start,"end":end,"unit":u,"depth":d});cursor=end
    hi=cursor+1;counts["unsampled_gap"]+=1
    expected.append(["s:segment","n:","n:",f"i:{cursor}",f"i:{hi}","s:unsampled_gap","n:","n:","n:","n:"])
    a={"start_second":0,"end_second":hi,"series":"Synthetic","intervals":rows}
    out=export_csv({**a,"intervals":list(reversed(rows))})
    grid=list(csv.reader(io.StringIO(out,newline=""),strict=True))
    assert len(grid)==2067 and len(expected)==2049 and all(len(r)==10 for r in grid)
    assert grid[18:]==expected
    meta={r[1]:r[2] for r in grid[1:18]}
    observed=counts["observed_zero"]+counts["observed_positive"]
    assert meta["s:known_depth_mm"]=="s:"+str(Fraction(total))
    assert meta["s:observed_seconds"]=="i:"+str(observed)
    assert meta["s:null_seconds"]=="i:"+str(counts["reported_null"])
    assert meta["s:gap_seconds"]=="i:"+str(counts["unsampled_gap"])
    assert meta["s:coverage_observed"]=="s:"+str(Fraction(observed,hi))
    assert meta["s:coverage_reported_null"]=="s:"+str(Fraction(counts["reported_null"],hi))
    assert meta["s:coverage_unsampled_gap"]=="s:"+str(Fraction(counts["unsampled_gap"],hi))
    assert meta["s:zero_intervals"]=="i:"+str(zero)
    assert restore_csv(out)==a and export_csv(a)==out
    bad=out.replace("s:observed_positive","s:reported_null",1)
    try:restore_csv(bad)
    except ValueError:pass
    else:raise AssertionError("changed status accepted")
    return {"source_pr":573,"source_head":"125c6d1333069968f91c420767b32084056c4645","source_sha256":PIN,"runtime":sys.version.split()[0],"original_intervals":len(rows),"segment_rows":len(expected),"rows_including_header":len(grid),"segment_cells_exact":len(expected)*10,"canonical_input_sha256":digest(canon(a)),"csv_sha256":digest(out.encode()),"csv_bytes":len(out.encode()),"known_depth_mm":str(Fraction(total)),"counts":counts,"restored_all_original_records":True,"changed_status_refused":True,"scope":"Direct isolated standard-library typed CSV. No actual spreadsheet app or host."}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
