"""Fixed reviewed outline→length preflight→v9 direct render; not installed host."""
import hashlib,html,json,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
pins={"outline.py":"c3e79c24d642956f7d3ad611b6d1ac25e53b7e18485433782bce4de0bc22a106",
      "text_budget_matrix.py":"3ab1ec369408de6d1ea715441290c6ee36e4382d94faa8aea78a6c9a648623c4",
      "logical_pages_html.py":"ed41464827aba45e2e26fcd6fa929f705c29ec80e7e2ca5cc3568a810d67c7e0"}
def sha(b):return hashlib.sha256(b).hexdigest()
for file,digest in pins.items():assert sha((here/file).read_bytes())==digest
from logical_pages_html import render
raw=("# Root\n##\n# ###\n## Report ###\n## "+"é"*240+"\n## "+"é"*241+"\n## A\u0001B\n").encode("utf8")
outline=json.loads(subprocess.check_output([sys.executable,str(here/"outline.py")],input=raw))
texts=[{"id":"line"+str(h["line"]),"text":h["title"]} for h in outline["headings"]]
budget=json.loads(subprocess.check_output([sys.executable,str(here/"text_budget_matrix.py")],input=json.dumps({"texts":texts}).encode()))
empty=[f["line"] for f in outline["findings"] if f["kind"]=="empty_title"]
assert empty==[2,3]
expected=[(True,True),(False,False),(False,False),(True,True),(True,True),(False,False),(True,False)]
fixture={"pages":[["Report","Body"]],"heading_locations":[{"heading":"Report","page":1,"line":1}],"text":"Report\nBody","scope":"prewrapped logical lines; not physical print measurement"}
assert len(texts)==len(expected)
result=[]
for h,b,(expected_length,expected_accept) in zip(outline["headings"],budget["records"],expected):
    line,title=h["line"],h["title"]
    length=b["profiles"]["logical_title"]["fits_length"]
    assert length is expected_length
    try:
        out=render({"title":title,"receipt":fixture});accepted=True
        assert "<h1>"+html.escape(title)+"</h1>" in out["html"]
    except ValueError as e:
        accepted=False;assert str(e)=="invalid line"
    assert accepted is expected_accept
    result.append({"line":line,"codepoints":len(title),"length_fits":length,"render_accepts":accepted,"empty_title":line in empty})
assert [r["line"] for r in result if r["length_fits"] and not r["render_accepts"]]==[7]
print(json.dumps({"grade":"actual isolated CLI composition and reviewed direct render; not native Pocket or visual",
 "source_hashes":pins,"input_sha256":sha(raw),"empty_heading_lines":empty,"results":result,
 "old_bug_fixed":True,"length_only_countercontrol_preserved":True},indent=2,sort_keys=True))
