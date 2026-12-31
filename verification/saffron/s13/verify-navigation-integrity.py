import copy,hashlib,json,platform
from pathlib import Path
from manual import compile_manual
from navigation_audit import verify_navigation,Refusal
sha=lambda b:hashlib.sha256(b).hexdigest()
prior=Path("prior-manual-depth.json").read_bytes();assert sha(prior)=="0e81049b901b867529a48ec255f2f3a749231292402d3991274772810840fcb7"
q=json.loads(prior)["cases"][0]["input"]
o=compile_manual(q);html=o["html"];assert verify_navigation(o) is True
cases=[{"id":"original-deep-manual","input":q,"reused":True,"expected":True,"actual":True,"html_sha256":sha(html.encode()),"status":"PASS"}]
# Change only generated inert document markup, not the compiler, source or executable code.
for name,old,new in [
 ("missing-resolved-link",'<a href="#s-leaf">向こう</a>','向こう'),
 ("wrong-heading-level",'<h5 id="s-leaf">測定</h5>','<h4 id="s-leaf">測定</h4>'),
 ("duplicate-heading-id",'<h3 id="s-sibling">測定</h3>','<h3 id="s-a">測定</h3>'),
 ("duplicate-reference-link",'<a href="#s-root">Back</a>','<a href="#s-root">Back</a><a href="#s-root">Back</a>')]:
    assert old in html
    bad=copy.deepcopy(o);bad["html"]=html.replace(old,new,1);assert bad["html"]!=html
    try:verify_navigation(bad)
    except Refusal as e:
        assert e.code=="compiler_navigation"
        cases.append({"id":name,"input":{"original_receipt":"PR275","replace_literal":old,"with_literal":new},"expected":"compiler_navigation","actual":e.code,"html_sha256":sha(bad["html"].encode()),"status":"EXPECTED_REFUSAL"})
    else:raise AssertionError(name)
print(json.dumps({"grade":"actual isolated","sources":[{"path":"portable_alpha_quarry/v2/aq12/manual.py","ref":"d8f2a7efdb018fd22e939f48a075817a200681e3","sha256":sha(Path("manual.py").read_bytes())},{"path":"portable_alpha_quarry/v2/aq12/navigation_audit/navigation_audit.py","ref":"d8f2a7efdb018fd22e939f48a075817a200681e3","sha256":sha(Path("navigation_audit.py").read_bytes())},{"path":"evidence/saffron/s13/manual-depth-result.json","ref":"dec3680dfa583d00e5b1a4f5fc4d10093682d338","sha256":sha(prior)}],"python":platform.python_version(),"command":"python3 -B verify-navigation-integrity.py > navigation-integrity-result.json","cases":cases,"summary":{"passed":5,"failed":0,"positive":1,"refusals":4},"negative_control":"four inert markup corruption controls refused","limits":"Direct reviewed compile_manual and verify_navigation functions only; wrapper load_compiler/exec, arbitrary markup, browser, screen reader, native render and deployment not run."},indent=2,ensure_ascii=False))
