"""Independent maximum long-form tag matrix grid and source literal identities."""
import csv,hashlib,io,json,sys
from pathlib import Path
from tag_coverage_csv import export_csv,verify_csv
PIN="98cc871f69cc29e99a10b841c8d0a14b3a2712822d46d67d65588aa1b76e5083"
assert hashlib.sha256(Path(__file__).with_name("tag_coverage_csv.py").read_bytes()).hexdigest()==PIN
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(a):return json.dumps(a,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def run():
    labels=[f'T{i:02},"'+("café" if i%2 else "cafe\u0301")+"🐸" for i in range(64)]
    notes=[];expected={}
    for i in range(64):
        body="A🐸e\u0301";nid="N"+str(i).zfill(2);claimed=[(i*4+j)%64 for j in range(4)]
        notes.append({"id":nid,"text":body,"sha256":sha(body.encode()),"tags":[{"tag":labels[k],"start":j,"end":j+1,"quote":body[j:j+1]} for j,k in enumerate(claimed)]})
        for k,label in enumerate(labels):expected[(nid,label)]=int(k in claimed)
    a={"notes":notes};s=export_csv({"notes":notes[::-1]})
    grid=list(csv.reader(io.StringIO(s,newline=""),strict=True));header=grid[0]
    assert len(grid)==4235 and all(len(r)==14 for r in grid)
    cells=[r for r in grid[1:] if r[0]=="s:cell"];assert len(cells)==4096
    seen={}
    for r in cells:
        key=(r[1][2:],r[2][2:]);assert key not in seen
        count=int(r[7][2:]);assert r[7]=="i:"+str(count)
        assert all(x=="n:" for k,x in enumerate(r) if k not in (0,1,2,7))
        seen[key]=count
    assert seen==expected
    note_rows=[r for r in grid[1:] if r[0]=="s:note"]
    for r,n in zip(note_rows,notes):
        assert r[1:9]==["s:"+n["id"],"n:","s:text","s:"+n["sha256"],"i:4","i:8","i:4","i:4"]
    tag_rows=[r for r in grid[1:] if r[0]=="s:tag"]
    assert {r[2][2:] for r in tag_rows}==set(labels)
    assert all(r[7]=="i:4" and r[9:12]==["i:4","i:60","s:1/16"] for r in tag_rows)
    assert verify_csv(a,s) and export_csv(a)==s
    bad=s.replace("i:0","i:1",1)
    try:verify_csv(a,bad)
    except ValueError:pass
    else:raise AssertionError("changed count accepted")
    return {"source_pr":585,"source_head":"ef38b048d70986ef08f4cf0d95c67af469131bcf","source_sha256":PIN,"runtime":sys.version.split()[0],"input_sha256":sha(canon(a)),"csv_sha256":sha(s.encode()),"csv_bytes":len(s.encode()),"rows_including_header":len(grid),"matrix_cells":len(cells),"matrix_typed_grid_cells":len(cells)*14,"note_rows":len(note_rows),"tag_rows":len(tag_rows),"counts_sum":sum(seen.values()),"changed_count_refused":True,"scope":"Actual isolated synthetic literal summary; no inference, spreadsheet app or installed host."}
if __name__=="__main__":print(json.dumps(run(),sort_keys=True,indent=2))
