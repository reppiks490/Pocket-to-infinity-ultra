import hashlib,json,platform
from pathlib import Path
from html.parser import HTMLParser
from old_logical_pages_html import render as old_render
from new_logical_pages_html import render as new_render
RULE="h1{overflow-wrap:anywhere;white-space:pre-wrap}"
def sha(b):return hashlib.sha256(b).hexdigest()
class Title(HTMLParser):
    def __init__(self):super().__init__();self.active=False;self.value=""
    def handle_starttag(self,t,a):
        if t=="h1":self.active=True
    def handle_endtag(self,t):
        if t=="h1":self.active=False
    def handle_data(self,s):
        if self.active:self.value+=s
def run():
    old=Path("old_logical_pages_html.py").read_bytes();new=Path("new_logical_pages_html.py").read_bytes()
    assert new.replace(RULE.encode(),b"",1)==old and new.count(RULE.encode())==1
    prior=Path("title-reflow-candidate-result.json").read_bytes()
    assert sha(prior)=="132e77ec5d95599dbb6a996a74a4e54f8453912aa364d9a54d654c4e9470a895"
    inputs=json.loads(prior)["cases"];cases=[]
    for c in inputs:
        a=c["input"]
        if c["status"]=="EXPECTED_REFUSAL":
            outcomes=[]
            for f in (old_render,new_render):
                try:f(a)
                except ValueError as exc:outcomes.append(str(exc))
                else:raise AssertionError("expected refusal")
            assert outcomes==["invalid line","invalid line"]
            actual={"old":outcomes[0],"new":outcomes[1]};expected={"old":"invalid line","new":"invalid line"}
            cases.append({"id":c["id"],"input":a,"expected":expected,"actual":actual,"status":"REPLAY_EXPECTED_REFUSAL"})
        else:
            x=old_render(a);y=new_render(a)
            assert y["html"].replace(RULE,"",1)==x["html"] and y["html"].count(RULE)==1
            assert x["html_sha256"]==sha(x["html"].encode()) and y["html_sha256"]==sha(y["html"].encode())
            assert all(x[k]==y[k] for k in ("page_count","line_count","scope"))
            p=Title();p.feed(y["html"]);assert p.value==a["title"]
            expected={"prior_wrap_count":2,"new_wrap_count":3,"title_preserved":True,"html_otherwise_identical":True,"page_line_scope_identical":True}
            actual={"prior_wrap_count":x["html"].count("overflow-wrap:anywhere"),"new_wrap_count":y["html"].count("overflow-wrap:anywhere"),"title_preserved":p.value==a["title"],"html_otherwise_identical":y["html"].replace(RULE,"",1)==x["html"],"page_line_scope_identical":all(x[k]==y[k] for k in ("page_count","line_count","scope"))}
            assert actual==expected
            cases.append({"id":c["id"],"input":a,"expected":expected,"actual":actual,"old_html_sha256":x["html_sha256"],"new_html_sha256":y["html_sha256"],"status":"REPLAY_STATIC_PASS"})
    assert cases[0]["actual"]["new_wrap_count"]!=2
    return {"source_pin":"82549d9527532f2acdafa3066f48830ff7c341e1","source_sha256":sha(new),"prior_source_pin":"64cee0bbf864a68bc83098841e2e5c7b6b606d55","prior_source_sha256":sha(old),"prior_receipt_ref":"7d677c39f067c4e40586b0c231768877302ac317","prior_receipt_sha256":sha(prior),"python":platform.python_version(),"cases":cases,"countercontrol":"old two-wrap-rule expectation would reject corrected candidate","viewport_measurements":{"320px":"NOT_RUN","375px":"NOT_RUN","768px":"NOT_RUN"},"scope":"static candidate correction confirmed, exact prior vectors reused; not measured browser overflow, print fit, native invocation or deployment"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
