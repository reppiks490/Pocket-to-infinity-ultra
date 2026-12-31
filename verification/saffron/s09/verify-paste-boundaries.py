"""S09 typed paste boundary and inverse controls on exact candidate source."""
import hashlib,json,platform
from pathlib import Path
from literal_paste_preview import preview
PIN="a058105b364942ce550926fa5be76cb1d4466f7e"
def stable(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"))
cases=[]
def req(h,w,anchor,expected,replacement,patches=()):
    rows=[[None]*w for _ in range(h)]
    for i,j,v in patches:rows[i][j]=v
    return dict(rows=rows,anchor=anchor,expected=expected,replacement=replacement)
def check(name,x,exp):
    before=stable(x["rows"])
    try:
        r=preview(x)
        actual=dict(changes=r["changes"],unchanged=r["unchanged_cells"],inverse=r["inverse"],original_preserved=stable(x["rows"])==before,inverse_restores=stable(preview({"rows":r["rows"],**r["inverse"]})["rows"])==before)
    except ValueError as e:actual=str(e)
    assert stable(actual)==stable(exp),(name,actual,exp)
    assert stable(x["rows"])==before
    cases.append(dict(id=name,input=x,expected=exp,actual=actual,status="refused_as_expected" if isinstance(exp,str) else "pass"))
def expected(anchor,old,new,changes,unchanged=0):
    return dict(changes=changes,unchanged=unchanged,inverse=dict(anchor=anchor,expected=new,replacement=old),original_preserved=True,inverse_restores=True)
x=req(1,27,"Z1",[[None,False]],[[0,0.0]],[(0,26,False)])
check("Z-to-AA",x,expected("Z1",[[None,False]],[[0,0.0]],[dict(cell="Z1",before=None,after=0),dict(cell="AA1",before=False,after=0.0)]))
x=req(1,128,"DX1",[[None]],[[True]])
check("last-column",x,expected("DX1",[[None]],[[True]],[dict(cell="DX1",before=None,after=True)]))
x=req(256,1,"A256",[[None]],[[0]])
check("last-row",x,expected("A256",[[None]],[[0]],[dict(cell="A256",before=None,after=0)]))
x=req(1,2,"A1",[[0,False]],[[0,False]],[(0,0,0),(0,1,False)])
check("no-op",x,expected("A1",[[0,False]],[[0,False]],[],2))
for name,x,err in [
("extra-column",req(1,129,"A1",[[None]],[[0]]),"invalid grid"),
("extra-row",req(257,1,"A1",[[None]],[[0]]),"invalid grid"),
("column-overflow",req(1,128,"DY1",[[None]],[[0]]),"paste outside grid"),
("row-overflow",req(256,1,"A257",[[None]],[[0]]),"paste outside grid"),
("two-cell-cross-edge",req(1,128,"DX1",[[None,None]],[[1,2]]),"paste outside grid"),
("stale-null-zero",req(1,1,"A1",[[0]],[[None]]),"stale expected cell"),
]:
    check(name,x,err)
assert cases[0]["actual"]["changes"][1]["cell"]=="AA1" and cases[0]["actual"]["changes"][1]["before"] is False
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/p12/literal_paste_preview/literal_paste_preview.py",source_sha256=hashlib.sha256(Path("literal_paste_preview.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(wrong_wrap_cell="A1",expected_cell="AA1",detected=True),limitations="Direct literal grid preview and inverse only. No spreadsheet file, formula execution, real edits or native host. Bounds tested separately by row and column, not simultaneous full grid."),sort_keys=True,separators=(",",":")))
