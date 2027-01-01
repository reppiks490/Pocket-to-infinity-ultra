"""Independent literal maximum typed marginal rebin grid."""
import csv,io,json,hashlib
from pathlib import Path
from rebin_csv import export,read_rows
FIELDS=("kind","id","index","detail","start","end","mass","present","raw","state","possible_targets","forced_sources","possible_sources","unknown_possible_sources","known_lower","known_upper","lower","upper","upper_status","exact","outward_lower","outward_upper","lower_residual","upper_residual","certified_nearest")
def main():
    a=list(map(str,range(33)));d=dict(source_edges=a,target_edges=a,mass=[{"value":"1"}]*32,places=2,mode="half_even")
    r=[]
    for k,v in [("source_edges",a),("target_edges",a),("total_mass","32"),("known_total_mass","32"),("total_mass_status","finite"),("all_exact",True),("places",2),("mode","half_even"),("scope","Marginal half-open abstract nonnegative mass bounds; lower is attainable with unknown mass zero, not imputed actual mass. Any possible unknown source makes upper unbounded; known-only bounds separate. Individual extrema not necessarily joint.")]:r.append(dict(kind="summary",id=k,detail=v))
    for k in ("absent","null","blank","invalid","observed"):r.append(dict(kind="state",state=k,detail=32 if k=="observed" else 0))
    for i in range(32):r.append(dict(kind="source",index=i,start=str(i),end=str(i+1),mass="1",present=True,raw="1",state="observed",possible_targets=[i]))
    for i in range(32):r.append(dict(kind="target",index=i,start=str(i),end=str(i+1),forced_sources=[i],possible_sources=[i],unknown_possible_sources=[],known_lower="1",known_upper="1",lower="1",upper="1",upper_status="finite",exact="1",outward_lower="1.00",outward_upper="1.00",lower_residual="0",upper_residual="0",certified_nearest="1.00"))
    raw=export(d);assert raw==export(d);g=list(csv.reader(io.StringIO(raw,newline="")));assert tuple(g[0])==FIELDS;target=[[json.dumps(x.get(k),ensure_ascii=True,sort_keys=True,separators=(",",":")) for k in FIELDS] for x in r]
    assert g[1:]==target and len(target)==78;assert len(read_rows(raw))==78
    refused=0
    for z in (raw.replace("kind,","wrong,",1),raw.replace("null","NaN",1),raw+"x\r\n"):
        try:read_rows(z)
        except ValueError:refused+=1
    assert refused==3
    wrong=[x[:] for x in target];wrong[-1][17]='"2"';assert wrong!=g[1:]
    return dict(rows=78,columns=25,exact_cells=1950,shape_refusals=refused,wrong_value_detected=True,max_csv_sha256=hashlib.sha256(raw.encode()).hexdigest(),source_sha256=hashlib.sha256(Path("rebin_csv.py").read_bytes()).hexdigest(),scope="Independent literal maximum abstract rebin typed grid, no spreadsheet/installed host evidence")
if __name__=="__main__":print(json.dumps(main(),indent=2,sort_keys=True))
