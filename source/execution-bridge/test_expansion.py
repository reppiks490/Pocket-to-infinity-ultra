import unittest, math, json, hashlib
from pocket_executor import Executor
from pathlib import Path
CASES=Path(__file__).with_name("expansion-cases.json")
def build_cases():
    c=[]
    def add(route,args,expected=None,status="EXECUTED"):
        c.append(dict(id=f"{route}-{len(c):04}",route=route,args=args,expected=expected,status=status))
    # Independent closed-form or literal expected results; varying datasets not duplicated requests.
    for n in range(1,31):
        add("math.quantile",{"values":[2*i for i in range(n+1)],"q":0.25},{"quantile":n/2})
        add("math.correlation",{"x":list(range(n+1)),"y":[-(3*i+5) for i in range(n+1)]},{"correlation":-1})
        add("math.linear_fit",{"x":list(range(n+1)),"y":[3*i-2 for i in range(n+1)]},{"slope":3,"intercept":-2,"r_squared":1})
        add("math.returns",{"values":[100,100+n,100],"kind":"simple"},{"returns":[n/100,-n/(100+n)]})
        add("math.histogram",{"values":[0]*n+[1]*2+[2]*3,"edges":[0,1,2]},{"counts":[n,5],"underflow":0,"overflow":0})
        add("data.json_pointer",{"value":{"a/b":{"~x":[0,n]}},"pointer":"/a~1b/~0x/1"},{"value":n})
        add("data.json_diff",{"left":{"a":n,"b":1},"right":{"a":n+1,"c":2}},{"added":["/c"],"removed":["/b"],"changed":["/a"]})
        add("data.deduplicate",{"items":[n,n,n+1,{"x":n},{"x":n}]},{"items":[n,n+1,{"x":n}],"removed":2})
        add("data.group_count",{"rows":[{"k":"a"}]*n+[{"k":"b"}]*2,"key":"k"},{"groups":[{"value":"a","count":n},{"value":"b","count":2}]})
        add("data.join",{"left":[{"id":n,"a":1},{"id":n+1,"a":2}],"right":[{"id":n,"b":3}],"key":"id","kind":"left"},{"rows":[{"left":{"id":n,"a":1},"right":{"id":n,"b":3}},{"left":{"id":n+1,"a":2},"right":None}]})
        add("text.metrics",{"text":"abc "*n},{"bytes":4*n,"characters":4*n,"words":n,"lines":1})
        add("text.lines",{"text":"\n".join(str(i) for i in range(n)),"start":1,"limit":1},{"lines":["0"],"total":n})
    bad={
      "math.quantile":[{"values":[],"q":.2},{"values":[1],"q":-1},{"values":[1],"q":2},{"values":[True],"q":.2},{"values":[1],"q":"0.5"}],
      "math.correlation":[{"x":[1],"y":[2]},{"x":[1,1],"y":[1,2]},{"x":[1,2],"y":[3]},{"x":[True,2],"y":[3,4]},{"x":[1,2],"y":[3,3]}],
      "math.linear_fit":[{"x":[1],"y":[2]},{"x":[1,1],"y":[1,2]},{"x":[1,2],"y":[3]},{"x":[1,2],"y":[True,4]},{"x":[],"y":[]}],
      "math.returns":[{"values":[0,1],"kind":"simple"},{"values":[1,-1],"kind":"log"},{"values":[1],"kind":"simple"},{"values":[1,2],"kind":"other"},{"values":[True,2],"kind":"simple"}],
      "math.histogram":[{"values":[1],"edges":[0]},{"values":[1],"edges":[1,0]},{"values":[1],"edges":[0,0]},{"values":[True],"edges":[0,1]},{"values":[],"edges":[0,1]}],
      "data.json_pointer":[{"value":{},"pointer":"/missing"},{"value":[1],"pointer":"/01"},{"value":[1],"pointer":"/-"},{"value":{},"pointer":"bad"},{"value":{"x":1},"pointer":"/x~2"}],
      "data.json_diff":[{"left":1},{"right":1},{"left":1,"right":2,"extra":3},{"left":{},"right":{},"path":"/"},{"left":1,"right":2,"mode":"apply"}],
      "data.deduplicate":[{"items":"abc"},{"items":{}},{"items":None},{},{"items":[],"extra":1}],
      "data.group_count":[{"rows":[{}],"key":"x"},{"rows":[1],"key":"x"},{"rows":[],"key":""},{"rows":[],"key":3},{"rows":{},"key":"x"}],
      "data.join":[{"left":[{}],"right":[],"key":"x","kind":"inner"},{"left":[],"right":[{}],"key":"x","kind":"inner"},{"left":[],"right":[],"key":"x","kind":"cross"},{"left":{},"right":[],"key":"x","kind":"left"},{"left":[],"right":[],"key":3,"kind":"inner"}],
      "text.metrics":[{"text":3},{"text":None},{},{"text":"x","extra":1},{"text":[]}],
      "text.lines":[{"text":"a","start":0,"limit":1},{"text":"a","start":1,"limit":0},{"text":"a","start":1,"limit":101},{"text":3,"start":1,"limit":1},{"text":"a","start":True,"limit":1}]
    }
    for r,values in bad.items():
        for a in values:add(r,a,status="REFUSED")
    return c
if not CASES.exists():CASES.write_text(json.dumps(build_cases(),ensure_ascii=False,separators=(",",":"))+"\n")
def compare(test,actual,expected):
    if type(expected) in (int,float) and type(actual) in (int,float):test.assertAlmostEqual(actual,expected,places=10)
    elif isinstance(expected,list):
        test.assertEqual(len(actual),len(expected))
        for a,b in zip(actual,expected):compare(test,a,b)
    elif isinstance(expected,dict):
        for k,v in expected.items():compare(test,actual[k],v)
    else:test.assertEqual(actual,expected)

class Expansion(unittest.TestCase):pass
def case_test(c):
    def run(self):
        r=Executor().run(c["route"],c["args"],"execute")
        self.assertEqual(r["status"],c["status"],r)
        if c["status"]=="EXECUTED":compare(self,r["result"],c["expected"])
        else:self.assertFalse(r["attempted"])
    return run
for c in json.loads(CASES.read_text()):
    setattr(Expansion,"test_"+c["id"].replace(".","_").replace("-","_"),case_test(c))
class Workflow(unittest.TestCase):
    def test_dependency_and_independent(self):
        from workflow import run_workflow
        spec=[{"id":"a","route":"math.summary","arguments":{"values":[2,4]}},{"id":"b","route":"math.sha256","arguments":{"text":"x"}},{"id":"c","route":"math.quantile","arguments":{"values":[{"$ref":"a","path":"/mean"},7],"q":0.5}}]
        r=run_workflow(Executor(),spec,"execute")
        self.assertEqual(r["status"],"WORKFLOW_EXECUTED");self.assertEqual(r["steps"][2]["receipt"]["result"]["quantile"],5)
    def test_unknown_preflight_no_call(self):
        from workflow import run_workflow
        calls=[]
        r=run_workflow(Executor(lambda *a:calls.append(a)),[{"id":"a","route":"github.repository","arguments":{"repo":"a/b"}},{"id":"b","route":"unknown","arguments":{}}],"execute")
        self.assertEqual(r["status"],"REFUSED");self.assertEqual(calls,[])
    def test_failure_skips_dependency_not_independent(self):
        from workflow import run_workflow
        r=run_workflow(Executor(lambda *a:{}),[{"id":"a","route":"github.repository","arguments":{"repo":"a/b"}},{"id":"b","route":"math.sha256","arguments":{"text":{"$ref":"a","path":"/full_name"}}},{"id":"c","route":"math.sha256","arguments":{"text":"ok"}}],"execute")
        self.assertEqual(r["status"],"WORKFLOW_PARTIAL");self.assertEqual({x["id"]:x["receipt"]["status"] for x in r["steps"]},{"a":"PROVIDER_FAILED","b":"DEPENDENCY_FAILED","c":"EXECUTED"})
class WorkflowDurability(unittest.TestCase):
    def test_workflow_journal(self):
        import tempfile
        from receipt_journal import Journal
        from workflow import run_workflow
        with tempfile.TemporaryDirectory() as d:
            j=Journal(Path(d)/"receipt.json")
            r=run_workflow(Executor(),[{"id":"first","route":"text.metrics","arguments":{"text":"hi"}}],"execute")
            h=j.append(r);rows,head=j.read(h)
            self.assertEqual(head,h);self.assertEqual(rows[0]["receipt"]["route"],"workflow")
            self.assertEqual(rows[0]["receipt"]["result_sha256"],r["result_sha256"])
            self.assertNotIn("steps",rows[0]["receipt"])
    def test_large_cycle_preflight(self):
        from workflow import run_workflow
        steps=[{"id":"s"+str(i),"route":"math.sha256","arguments":{"text":{"$ref":"s"+str((i+1)%32),"path":"/sha256"}}} for i in range(32)]
        self.assertEqual(run_workflow(Executor(),steps,"execute")["status"],"REFUSED")
    def test_large_acyclic(self):
        from workflow import run_workflow
        steps=[{"id":"s"+str(i),"route":"math.sha256","arguments":{"text":{"$ref":"s"+str(i-1),"path":"/sha256"} if i else "start"}} for i in range(32)]
        result=run_workflow(Executor(),list(reversed(steps)),"execute")
        self.assertEqual(result["status"],"WORKFLOW_EXECUTED");h="start"
        for r in result["steps"]:
            h=hashlib.sha256(h.encode()).hexdigest();self.assertEqual(r["receipt"]["result"]["sha256"],h)
    def test_cross_provider_ref(self):
        from workflow import run_workflow
        calls=[]
        e=Executor(lambda *args:calls.append(args))
        s=[{"id":"one","route":"math.sha256","arguments":{"text":"x"}},{"id":"two","route":"github.repository","arguments":{"repo":{"$ref":"one","path":"/sha256"}}}]
        self.assertEqual(run_workflow(e,s,"execute")["status"],"REFUSED");self.assertEqual(calls,[])
    def test_invalid_ref_subpath(self):
        from workflow import run_workflow
        s=[{"id":"one","route":"math.sha256","arguments":{"text":"x"}},{"id":"two","route":"math.sha256","arguments":{"text":{"$ref":"one","path":"/missing"}}}]
        self.assertEqual(run_workflow(Executor(),s,"execute")["steps"][1]["receipt"]["status"],"REFERENCE_FAILED")
class WorkflowStdio(unittest.TestCase):
    def test_real_stdio_plan_execute_and_journal(self):
        import subprocess,sys,tempfile
        from receipt_journal import Journal
        steps=[{"id":"first","route":"text.metrics","arguments":{"text":"abc"}},{"id":"second","route":"math.quantile","arguments":{"values":[{"$ref":"first","path":"/bytes"},5],"q":0.5}}]
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"journal.json")
            messages=[{"jsonrpc":"2.0","id":i,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"steps":steps,"mode":mode}}} for i,mode in enumerate(("plan","execute"),1)]
            p=subprocess.run([sys.executable,"mcp_stdio.py","--receipt-log",path],input="\n".join(map(json.dumps,messages))+"\n",text=True,capture_output=True,check=True,timeout=15)
            r=[json.loads(json.loads(x)["result"]["content"][0]["text"]) for x in p.stdout.splitlines()]
            self.assertEqual(r[0]["status"],"WORKFLOW_PLANNED")
            self.assertEqual(r[1]["status"],"WORKFLOW_EXECUTED");self.assertEqual(r[1]["steps"][1]["receipt"]["result"]["quantile"],4)
            journal,head=Journal(path).read(r[1]["journal_head_sha256"]);self.assertEqual(len(journal),1)
    def test_plan_is_no_network(self):
        from workflow import run_workflow
        calls=[]
        r=run_workflow(Executor(lambda *a:calls.append(a)),[{"id":"r","route":"huggingface.model_search","arguments":{"query":"x"}}])
        self.assertEqual(r["status"],"WORKFLOW_PLANNED");self.assertEqual(calls,[])
