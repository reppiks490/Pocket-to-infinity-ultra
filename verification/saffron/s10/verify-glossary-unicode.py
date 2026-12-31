"""Literal Unicode glossary offsets; manually specified code-point oracle."""
import hashlib,json,platform,unicodedata
from pathlib import Path
from glossary_index import index
SOURCE=Path(__file__).with_name("glossary_index.py")
def match(label,start,end):return dict(label=label,start=start,end=end)
def entry(term,matches):return dict(term=term,count=len(matches),matches=matches)
def expected(entries):return dict(offset_unit="Unicode code points",matching="literal nonoverlapping case-sensitive",entries=entries)
cases=[]
def positive(name,req,want):
    got=index(req);assert got==want,(name,got,want)
    for ent in got["entries"]:
        for m in ent["matches"]:
            text=next(n["text"] for n in req["notes"] if n["label"]==m["label"])
            assert text[m["start"]:m["end"]]==ent["term"]
    cases.append(dict(id=name,input=req,expected=want,actual=got,status="PASS"))
def refusal(name,req):
    try:index(req)
    except (ValueError,UnicodeError):cases.append(dict(id=name,input=req,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(name)
req=dict(notes=[dict(label="café",text="😀 café cafe\u0301 café"),dict(label="cafe\u0301",text="cafe\u0301")],terms=["café","cafe\u0301","\u0301","CAFÉ"])
positive("canonical-forms-and-offsets",req,expected([entry("café",[match("café",2,6),match("café",13,17)]),entry("cafe\u0301",[match("café",7,12),match("cafe\u0301",0,5)]),entry("\u0301",[match("café",11,12),match("cafe\u0301",4,5)]),entry("CAFÉ",[])]))
assert unicodedata.normalize("NFC",req["notes"][0]["text"]).count("café")==3
assert len("😀".encode("utf-16-le"))//2==2
req2=dict(notes=[dict(label="mixed",text="אב 👩\u200d💻 אב 👩\u200d💻")],terms=["אב","👩\u200d💻","\u200d","💻"])
positive("mixed-script-zwj-codepoint-spans",req2,expected([entry("אב",[match("mixed",0,2),match("mixed",7,9)]),entry("👩\u200d💻",[match("mixed",3,6),match("mixed",10,13)]),entry("\u200d",[match("mixed",4,5),match("mixed",11,12)]),entry("💻",[match("mixed",5,6),match("mixed",12,13)])]))
req3=dict(notes=[dict(label="overlap",text="aaa")],terms=["aa","a"])
positive("nonoverlapping-literal",req3,expected([entry("aa",[match("overlap",0,2)]),entry("a",[match("overlap",0,1),match("overlap",1,2),match("overlap",2,3)])]))
refusal("duplicate-exact-term",dict(notes=req["notes"],terms=["café","café"]))
refusal("lone-surrogate",dict(notes=[dict(label="x",text="\ud800")],terms=["x"]))
print(json.dumps(dict(source_pin="29d3c62e77c801692df01c6a90128938d8e7ed0e",source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),python=platform.python_version(),unicode=unicodedata.unidata_version,cases=cases,counterfactual="NFC collapses the distinct terms; UTF-16 counts the first emoji as two rather than one; overlapping aa gives two rather than one.",limits="Literal code-point spans only, not visual bidi, grapheme segmentation, normalization or native host."),sort_keys=True,indent=2,ensure_ascii=True))
