"""Logical pages preserve heading/first-body adjacency and all supplied lines."""
import hashlib,json,platform
from pathlib import Path
from plain_pages import paginate
cases=[]
def sec(h,*lines):return dict(heading=h,lines=list(lines))
def at(h,p,l):return dict(heading=h,page=p,line=l)
def positive(id,cap,ss,pages,locations):
    q=dict(lines_per_page=cap,sections=ss)
    want=dict(pages=pages,heading_locations=locations,text="\f".join("\n".join(p) for p in pages),scope="prewrapped logical lines; not physical print measurement")
    got=paginate(q);assert got==want
    flat=[line for p in got["pages"] for line in p];expected=[line for s in ss for line in [s["heading"],*s["lines"]]]
    assert flat==expected and all(1<=len(p)<=cap for p in pages)
    for s,l in zip(ss,locations):
        page=pages[l["page"]-1];i=l["line"]-1;assert page[i:i+2]==[s["heading"],s["lines"][0]]
    cases.append(dict(id=id,input=q,expected=want,actual=got,status="PASS"))
ss=[sec("Café","|Item|Qty|","|A|0|"),sec("Notes","é","👩\u200d💻")]
positive("one-slot-orphan-control",4,ss,[["Café","|Item|Qty|","|A|0|"],["Notes","é","👩\u200d💻"]],[at("Café",1,1),at("Notes",2,1)])
positive("exactly-two-slots",4,[sec("A","a"),sec("B","b")],[["A","a","B","b"]],[at("A",1,1),at("B",1,3)])
positive("minimum-capacity-and-continuation",2,[sec("A","a","b","c"),sec("B","","e")],[["A","a"],["b","c"],["B",""],["e"]],[at("A",1,1),at("B",3,1)])
positive("duplicate-heading-literal-locations",3,[sec("同","x"),sec("同","y")],[["同","x"],["同","y"]],[at("同",1,1),at("同",2,1)])
def refuse(id,cap,ss):
    q=dict(lines_per_page=cap,sections=ss)
    try:paginate(q)
    except ValueError:cases.append(dict(id=id,input=q,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
refuse("capacity-one",1,[sec("A","a")])
refuse("heading-without-body",3,[sec("A")])
refuse("embedded-form-feed",3,[sec("A","x\fy")])
refuse("embedded-line-separator",3,[sec("A","x\u2028y")])
refuse("blank-heading",3,[sec(" ","a")])
flat=[x for s in ss for x in [s["heading"],*s["lines"]]]
assert flat[:4][-1]=="Notes" and flat[4]=="é"
print(json.dumps(dict(source_pin="cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6",source_sha256=hashlib.sha256(Path("plain_pages.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,negative_control="Naive fixed-size chunking leaves Notes at bottom of first page.",limits="Logical prewrapped lines only; heading plus blank first body is literal contract, not graphical widow/orphan prevention or physical print measurement."),sort_keys=True,indent=2,ensure_ascii=True))
