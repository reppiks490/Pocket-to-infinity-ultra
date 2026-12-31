import copy, hashlib, json, sys, platform
from pathlib import Path
from html.parser import HTMLParser
from manual import compile_manual
PIN="d8f2a7efdb018fd22e939f48a075817a200681e3"
P="portable_alpha_quarry/v2/aq12/manual.py"
sha=lambda b: hashlib.sha256(b).hexdigest()
digest=lambda x: sha(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode())
class Extract(HTMLParser):
    def __init__(self):
        super().__init__(); self.main=False; self.nodes=[]; self.current=None
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=="main": self.main=True
        if self.main and t in ("h2","h3","h4","h5","p","li"):
            self.current=[t,a.get("id"),"",None]
        if self.current and t=="a": self.current[3]=a.get("href")
    def handle_data(self,s):
        if self.current: self.current[2]+=s
    def handle_endtag(self,t):
        if self.current and t==self.current[0]:
            self.nodes.append(self.current); self.current=None
        if t=="main": self.main=False
def sec(i,title,level,blocks=[]): return {"id":i,"title":title,"level":level,"blocks":blocks}
def ref(label,target): return {"type":"reference","label":label,"target":target}
q={"title":"Résumé — 測定","sections":[
    sec("root","Café",1,[ref("向こう","leaf")]),
    sec("a","Cafe\u0301",2),
    sec("b","Café",3,[{"type":"bullets","items":["α & β","零","🙂"]}]),
    sec("leaf","測定",4,[ref("Self","leaf"),ref("Back","root")]),
    sec("sibling","測定",2,[ref("Missing","absent")]),
    sec("last","Café",1)]}
expected={"parents":[None,"root","a","b","root",None],
 "nodes":[["h2","s-root","Café",None],["p",None,"向こう","#s-leaf"],["h3","s-a","Cafe\u0301",None],["h4","s-b","Café",None],["li",None,"α & β",None],["li",None,"零",None],["li",None,"🙂",None],["h5","s-leaf","測定",None],["p",None,"Self","#s-leaf"],["p",None,"Back","#s-root"],["h3","s-sibling","測定",None],["p",None,"Missing [missing target: absent]",None],["h2","s-last","Café",None]],
 "audit":[["root",0,"leaf","resolved"],["leaf",0,"leaf","resolved"],["leaf",1,"root","resolved"],["sibling",0,"absent","broken"]],
 "text":"Résumé — 測定\n\nTable of contents\n- Café [root]\n  - Cafe\u0301 [a]\n    - Café [b]\n      - 測定 [leaf]\n  - 測定 [sibling]\n- Café [last]\n\n## Café [root]\n向こう [see: leaf]\n\n### Cafe\u0301 [a]\n\n#### Café [b]\n- α & β\n- 零\n- 🙂\n\n##### 測定 [leaf]\nSelf [see: leaf]\nBack [see: root]\n\n### 測定 [sibling]\nMissing [missing target: absent]\n\n## Café [last]\n"}
def project(o):
    ex=Extract();ex.feed(o["html"])
    return {"parents":[n["parent"] for n in o["outline"]],"nodes":ex.nodes,"audit":[[n["source"],n["block_index"],n["target"],n["status"]] for n in o["reference_audit"]],"text":o["text"]}
cases=[]
o=compile_manual(q); actual=project(o); assert actual==expected
cases.append({"id":"depth4-return-and-literal-text","input":q,"input_sha256":digest(q),"expected":expected,"actual":actual,"status":"PASS"})
wrong=copy.deepcopy(expected);wrong["parents"][4]="leaf"
assert actual!=wrong
for label,mutate in [
 ("depth-five",lambda z:z["sections"][3].update(level=5)),
 ("skip-after-root",lambda z:z["sections"][1].update(level=3)),
 ("duplicate-anchor-distinct-title",lambda z:z["sections"][5].update(id="root"))]:
    z=copy.deepcopy(q);mutate(z)
    try: compile_manual(z)
    except ValueError as e:
        assert str(e)=="invalid_request";cases.append({"id":label,"input":z,"input_sha256":digest(z),"expected":"invalid_request","actual":str(e),"status":"EXPECTED_REFUSAL"})
    else: raise AssertionError(label)
print(json.dumps({"source":{"path":P,"ref":PIN,"sha256":sha(Path("manual.py").read_bytes())},"command":"python3 -B verify-manual-depth.py > manual-depth-result.json","environment":platform.python_version(),"grade":"actual isolated","cases":cases,"summary":{"passed":len(cases),"failed":0,"positive":1,"refusals":3},"negative_control":"Altered expected sibling parent detected","not_run":["browser or screen-reader","native deployment","physical print"]},ensure_ascii=False,indent=2))
