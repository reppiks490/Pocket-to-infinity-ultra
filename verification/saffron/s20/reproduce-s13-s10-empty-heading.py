"""Reproduce known S13→S10 composition gap in exact initial V3 pins."""
from pathlib import Path
import subprocess,json,hashlib,sys
root=Path(__file__).resolve().parent
assert hashlib.sha256((root/"outline/outline.py").read_bytes()).hexdigest()=="1fa7c23d390851500d8b05c153b10615bcd928a291772ac1d8273b639e48c3c9"
assert hashlib.sha256((root/"text/text_budget_matrix.py").read_bytes()).hexdigest()=="3ab1ec369408de6d1ea715441290c6ee36e4382d94faa8aea78a6c9a648623c4"
raw=("# Root\n##\n# ###\n## Report ###\n## "+("é"*240)+"\n## "+("é"*241)+"\n").encode("utf8")
a=json.loads(subprocess.check_output([sys.executable,str(root/"outline/outline.py")],input=raw))
headings=[{"id":"line"+str(x["line"]),"text":x["title"]} for x in a["headings"]]
b=json.loads(subprocess.check_output([sys.executable,str(root/"text/text_budget_matrix.py")],input=json.dumps({"texts":headings}).encode()))
actual=[{"line":x["line"],"text":x["title"] if len(x["title"])<20 else None,"length":len(x["title"]),"fits_length":r["profiles"]["logical_title"]["fits_length"]} for x,r in zip(a["headings"],b["records"])]
out={"input_sha256":hashlib.sha256(raw).hexdigest(),"outline_pin":"aa291f88ce6e0ac978e228e8912bb3a526a27bbb","text_pin":"b85720b849919f499ace9a8aaff570e71e88e218","actual":actual,"expected_empty_lines":[2,3],"actual_empty_lines":[f["line"] for f in a["findings"] if f["kind"]=="empty_title"],"expected_controls":{"4":"Report","5":240,"6":241},"grade":"actual isolated CLI composition; not native v9 export"}
assert 2 not in [x["line"] for x in actual]
assert actual[1]=={"line":3,"text":"###","length":3,"fits_length":True}
assert not out["actual_empty_lines"]
assert actual[-2]["length"]==240 and actual[-2]["fits_length"] is True
assert actual[-1]["length"]==241 and actual[-1]["fits_length"] is False
assert actual[2]["text"]=="Report"
print(json.dumps(out,indent=2,sort_keys=True))
