"""Literal document line endings: exact manually specified structure and restoration."""
import hashlib,json,platform
from pathlib import Path
from line_endings import split,restore
cases=[]
def r(text,ending):return {"text":text,"ending":ending}
def run(name,raw,rows,normalized,changed):
    want=dict(rows=rows,normalized_lf=normalized,changed=changed)
    got=split(raw);assert got==want,(name,got,want)
    restored=restore(got["rows"])["text"]
    assert restored.encode("utf-8")==raw.encode("utf-8")
    cases.append(dict(id=name,input=raw,expected=want,actual=got,restored_sha256=hashlib.sha256(restored.encode()).hexdigest(),status="PASS"))
raw="# Café\r\n\r\n| Item | Qty |\r| A | 0 |\n| B | é |\u0085## Notes\u2028👩\u200d💻\u2029"
rows=[r("# Café","CRLF"),r("","CRLF"),r("| Item | Qty |","CR"),r("| A | 0 |","LF"),r("| B | é |","NEL"),r("## Notes","LS"),r("👩\u200d💻","PS"),r("","NONE")]
run("mixed-report-order",raw,rows,"# Café\n\n| Item | Qty |\n| A | 0 |\n| B | é |\n## Notes\n👩\u200d💻\n",True)
run("empty","",[r("","NONE")],"",False)
run("preserve-literal-vt-ff-and-tab","A\vB\fC\tD\n",[r("A\vB\fC\tD","LF"),r("","NONE")],"A\vB\fC\tD\n",False)
run("distinguish-crlf-from-separate-breaks","A\r\r\nB",[r("A","CR"),r("","CRLF"),r("B","NONE")],"A\n\nB",True)
def refuse(name,rows):
    try:restore(rows)
    except (ValueError,UnicodeError):cases.append(dict(id=name,input=rows,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(name)
refuse("ambiguous-adjacent-crlf",[r("A","CR"),r("","LF"),r("B","NONE")])
refuse("missing-terminal-row",[r("A","LF")])
refuse("embedded-break-in-row",[r("A\u2028B","NONE")])
assert raw.splitlines()!=[x["text"] for x in rows]
assert raw.replace("\r\n","\n").encode()!=raw.encode()
print(json.dumps(dict(source_pin="9541837aa0df97372796ea3f4789e0850783899a",source_sha256=hashlib.sha256(Path("line_endings.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,counterfactual="splitlines loses the final empty row and normalized text does not reconstruct original bytes",limits="Plain text only. No document application, actual table render, active content or native host."),sort_keys=True,indent=2,ensure_ascii=True))
