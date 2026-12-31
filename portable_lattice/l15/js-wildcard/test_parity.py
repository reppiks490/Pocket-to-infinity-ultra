import json,random,subprocess,sys,unittest,collections
from pathlib import Path
HERE=Path("portable_lattice/l15/js-wildcard");NODE=["node",str(HERE/"cli.mjs")];PY=[sys.executable,"-m","portable_lattice.l15.wildcard.wildcard_shape"]
def invoke(argv,raw):return subprocess.run(argv,input=raw,capture_output=True)
def project(r):
    r=dict(r);r.pop("l15_source_sha256");r.pop("positional_aggregate_verified");r["schema"]="pocket-lattice-l15-js-wildcard-math-v1";return r
def fixture():
    return {"mode":"documents","before":[{"a":[None,1,1.0,True,{},[]],"é":None},{"a":[{"x":2}],"e\u0301":[]},{"a":[],"a.b":"n"}],"after":[{"a":[None,{"x":1.0}],"😀":"x"},{"a":[{"x":0},"x"],"é":{}}]}
def oracle(docs):
    out=collections.defaultdict(lambda:dict(occurrences=0,types=collections.Counter(),documents_present=0,documents_with_null=0,documents_with_nonnull=0,empty_objects=0,empty_arrays=0))
    names={type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string",list:"array",dict:"object"}
    def walk(v,path):
        yield path,v
        if type(v) is dict:
            for k,x in v.items():yield from walk(x,path+(("key",k),))
        elif type(v) is list:
            for x in v:yield from walk(x,path+(("any_index",True),))
    for doc in docs:
        flat=list(walk(doc,()))
        for path in {p for p,_ in flat}:
            values=[v for p,v in flat if p==path];r=out[path];r["documents_present"]+=1
            r["occurrences"]+=len(values);r["types"].update(names[type(v)] for v in values)
            r["documents_with_null"]+=any(v is None for v in values);r["documents_with_nonnull"]+=any(v is not None for v in values)
            r["empty_objects"]+=sum(type(v) is dict and not v for v in values);r["empty_arrays"]+=sum(type(v) is list and not v for v in values)
    return out
class Tests(unittest.TestCase):
    def paired(self,x):
        raw=json.dumps(x,ensure_ascii=True,separators=(",",":")).encode()
        a=invoke(NODE,raw);b=invoke(PY,raw)
        self.assertEqual(a.returncode,0,a.stderr.decode(errors="replace"));self.assertEqual(b.returncode,0,b.stderr.decode(errors="replace"))
        r=json.loads(a.stdout);self.assertEqual(r,project(json.loads(b.stdout)))
        for side in ("before","after"):
            docs=x[side] if x["mode"]=="documents" else [x[side]]
            expected=oracle(docs)
            for item in r["paths"]:
                path=tuple(next(iter(seg.items())) for seg in item["path"]);actual=dict(item[side]);self.assertEqual(actual.pop("documents_absent"),len(docs)-actual["documents_present"])
                zero=dict(occurrences=0,types={},documents_present=0,documents_with_null=0,documents_with_nonnull=0,empty_objects=0,empty_arrays=0)
                self.assertEqual(actual,expected.get(path,zero))
        return r
    def test_100_generated_pairs(self):
        rng=random.Random(15)
        values=[None,True,False,0,-2,1.0,-0.0,1.25,"private-sentinel","é","e\u0301","👨\u200d💻"]
        keys=["a","a.b","0","*","any_index","key","é","e\u0301","\ue000","😀"]
        def make(depth):
            k=rng.randrange(3) if depth else 0
            if k==0:return rng.choice(values)
            if k==1:return [make(depth-1) for _ in range(rng.randrange(4))]
            return {name:make(depth-1) for name in rng.sample(keys,rng.randrange(4))}
        for i in range(100):
            mode="value" if i%3==0 else "documents"
            b,a=(make(3),make(3)) if mode=="value" else ([make(3) for _ in range(rng.randrange(4))],[make(3) for _ in range(rng.randrange(4))])
            with self.subTest(i=i):self.paired(dict(mode=mode,before=b,after=a))
    def test_boundaries_unicode_and_types(self):
        deep=None
        for _ in range(24):deep=[deep]
        for x in [
          dict(mode="documents",before=[],after=[]),dict(mode="documents",before=[],after=[None]),
          dict(mode="value",before=[],after={}),dict(mode="value",before=[True,1,1.0,-0.0,None],after=[False,0,0.0]),
          dict(mode="value",before={"é":1,"e\u0301":2,"👨\u200d💻":3,"\ue000":4,"😀":5},after={"é":None}),
          dict(mode="value",before={"any_index":1,"*":[1],"a.b":2,"a":{"b":3}},after={"any_index":[]}),
          dict(mode="value",before=deep,after=None),dict(mode="value",before=[0]*1000,after=[]),
          dict(mode="value",before={"x"*128:"y"*4096},after={}),dict(mode="value",before=2**53-1,after=-(2**53-1))]:
            self.paired(x)
    def test_fixture_and_no_values_echo(self):
        x=fixture();x["before"][0]["secret"]="private-sentinel";r=self.paired(x);self.assertNotIn("private-sentinel",json.dumps(r))
        raw=json.dumps(x).encode();self.assertEqual(invoke(NODE,raw).stdout,invoke(NODE,raw).stdout)
        item=next(i for i in r["paths"] if i["path"]==[{"key":"a"},{"any_index":True}])
        self.assertEqual(item["before"]["documents_with_null"],1);self.assertEqual(item["before"]["documents_with_nonnull"],2)
    def test_refusals(self):
        deep=None
        for _ in range(25):deep=[deep]
        bad=[dict(mode="value",before=deep,after=None),dict(mode="documents",before=[None]*1001,after=[]),
             dict(mode="value",before=[None]*1001,after=[]),dict(mode="value",before="x"*4097,after=None),
             dict(mode="value",before={"x"*129:0},after=None),dict(mode="value",before=2**53,after=None),
             dict(mode="value",before="\ud800",after=None),dict(mode="unknown",before=[],after=[])]
        raws=[json.dumps(x).encode() for x in bad]+[b'{"before":0,"before":1,"after":null,"mode":"value"}',b'{"before":1e400,"after":null,"mode":"value"}',b'\xff',b'x'*1048577]
        for raw in raws:
            for cmd in (NODE,PY):self.assertEqual(invoke(cmd,raw).returncode,2)
    def test_core_import(self):
        r=subprocess.run(["node","--input-type=module","-e","import {compareJSON} from './portable_lattice/l15/js-wildcard/wildcard.mjs'; console.log(JSON.stringify(compareJSON(process.argv[1]).documents_before));",json.dumps(fixture())],capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr.decode(errors="replace"));self.assertEqual(json.loads(r.stdout),3)
if __name__=="__main__":unittest.main()

