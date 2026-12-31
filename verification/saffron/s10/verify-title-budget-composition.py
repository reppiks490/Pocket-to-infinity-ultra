"""Pinned direct-function title budget vs v9 renderer acceptance qualification."""
import hashlib,html,json
from pathlib import Path
here=Path(__file__).resolve().parent
pins={"text_budget_matrix.py":"3ab1ec369408de6d1ea715441290c6ee36e4382d94faa8aea78a6c9a648623c4",
      "logical_pages_html.py":"ed41464827aba45e2e26fcd6fa929f705c29ec80e7e2ca5cc3568a810d67c7e0"}
for file,expected in pins.items():assert hashlib.sha256((here/file).read_bytes()).hexdigest()==expected
from text_budget_matrix import report
from logical_pages_html import render
receipt={"pages":[["Report","Body"]],"heading_locations":[{"heading":"Report","page":1,"line":1}],
         "text":"Report\nBody","scope":"prewrapped logical lines; not physical print measurement"}
cases=[
("ordinary","Report",True,True),("empty","",False,False),("blank"," ",True,False),
("control","A\nB",True,False),("utf8_240","é"*240,True,True),("utf8_241","é"*241,False,False),
("astral_240","🙂"*240,True,True),("combining_240","e\u0301"*120,True,True),
("escaping","A & B",True,True)]
base=report({"texts":[{"id":i,"text":s} for i,s,_,_ in cases]})
assert "length only" in base["scope"]
results=[]
for (i,s,expected_length,expected_render),row in zip(cases,base["records"]):
    budget=row["profiles"]["logical_title"]["fits_length"]
    assert budget is expected_length
    payload={"title":s,"receipt":receipt}
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
    try:
        out=render(payload)
        accepted=True
        assert "<h1>"+html.escape(s)+"</h1>" in out["html"]
        assert hashlib.sha256(out["html"].encode()).hexdigest()==out["html_sha256"]
    except ValueError as exc:
        accepted=False;assert str(exc)=="invalid line"
    assert accepted is expected_render
    results.append({"case":i,"render_input_sha256":digest,"codepoints":len(s),"utf8_bytes":len(s.encode()),
                    "length_fits":budget,"renderer_accepts":accepted,"expected_length":expected_length,"expected_renderer":expected_render})
assert [r["case"] for r in results if r["length_fits"] and not r["renderer_accepts"]]==["blank","control"]
print(json.dumps({"grade":"actual isolated direct reviewed functions, not native host or deployed UI",
                  "text_source_pin":"b85720b849919f499ace9a8aaff570e71e88e218",
                  "renderer_source_pin":"64cee0bbf864a68bc83098841e2e5c7b6b606d55",
                  "source_hashes":pins,"results":results,"unqualified_length_implies_acceptance_disproved":True},indent=2,sort_keys=True))
