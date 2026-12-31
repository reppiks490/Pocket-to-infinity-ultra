"""S12 typed overlapping paste composition and guarded reverse-order undo."""
import hashlib,json,platform
from pathlib import Path
from literal_paste_preview import preview
PIN="a058105b364942ce550926fa5be76cb1d4466f7e"
def stable(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"))
cases=[]
def check(name,rows,patch,exp):
    req=dict(rows=rows,**patch);original=stable(rows)
    try:
        r=preview(req)
        actual={k:r[k] for k in ("rows","changes","unchanged_cells","inverse")}
    except ValueError as e:actual=str(e)
    assert stable(actual)==stable(exp),(name,actual,exp)
    assert stable(rows)==original
    cases.append(dict(id=name,input=req,expected=exp,actual=actual,status="refused_as_expected" if isinstance(exp,str) else "pass"))
    return actual
def changed(cell,before,after):return dict(cell=cell,before=before,after=after)
def patch(anchor,old,new):return dict(anchor=anchor,expected=old,replacement=new)
def result(rows,changes,inv,unchanged=0):return dict(rows=rows,changes=changes,unchanged_cells=unchanged,inverse=inv)
original=[[None,False,"x"],[1.0,-0.0,""]]
p1=patch("A1",[[None,False],[1.0,-0.0]],[[0,True],[1,0.0]])
g1=[[0,True,"x"],[1,0.0,""]]
r1=check("first-overlap-rectangle",original,p1,result(g1,[changed("A1",None,0),changed("B1",False,True),changed("A2",1.0,1),changed("B2",-0.0,0.0)],patch("A1",p1["replacement"],p1["expected"])))
p2=patch("B1",[[True,"x"],[0.0,""]],[[1,"y"],[-0.0,None]])
g2=[[0,1,"y"],[1,-0.0,None]]
r2=check("second-overlap-rectangle",g1,p2,result(g2,[changed("B1",True,1),changed("C1","x","y"),changed("B2",0.0,-0.0),changed("C2","",None)],patch("B1",p2["replacement"],p2["expected"])))
check("undo-first-out-of-order",g2,r1["inverse"],"stale expected cell")
r3=check("undo-second-restores-first",g2,r2["inverse"],result(g1,[changed("B1",1,True),changed("C1","y","x"),changed("B2",-0.0,0.0),changed("C2",None,"")],p2))
check("undo-first-restores-original",r3["rows"],r1["inverse"],result(original,[changed("A1",0,None),changed("B1",True,False),changed("A2",1,1.0),changed("B2",0.0,-0.0)],p1))
check("apply-second-on-original-stale",original,p2,"stale expected cell")
assert cases[2]["actual"]=="stale expected cell"
print(json.dumps(dict(source_commit=PIN,source_path="portable_pepe/p12/literal_paste_preview/literal_paste_preview.py",source_sha256=hashlib.sha256(Path("literal_paste_preview.py").read_bytes()).hexdigest(),runtime=platform.python_version(),grade="actual isolated",cases=cases,negative_control=dict(wrong_undo_order="first before second",detected=True),limitations="Pure literal grid previews only. No actual application state, persistence, formula evaluation, spreadsheet file edits, general undo stack or native invocation."),sort_keys=True,indent=2))
