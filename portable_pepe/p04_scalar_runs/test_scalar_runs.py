import itertools,json,pathlib,subprocess,sys
p=pathlib.Path(__file__).with_name("scalar_runs.py")
def call(a):
    return subprocess.run([sys.executable,"-I","-B",str(p)],input=json.dumps(a),encoding="utf-8",capture_output=True,timeout=5)
n=0
for x,y in itertools.product([None,False,0,0.0,-0.0,"é","e\u0301"],repeat=2):
    vals=[x,x,y,y];same=json.dumps(x)==json.dumps(y)
    expect={"length":4,"runs":[{"value":x,"count":4}] if same else [{"value":x,"count":2},{"value":y,"count":2}]}
    r=call({"values":vals});assert r.returncode==0 and json.dumps(json.loads(r.stdout))==json.dumps(expect)
    d=call(expect);assert d.returncode==0 and json.dumps(json.loads(d.stdout))==json.dumps({"values":vals});n+=2
for a,expected in [({"values":[]},{"length":0,"runs":[]}),({"length":0,"runs":[]},{"values":[]}),({"values":[0]*4096},{"length":4096,"runs":[{"value":0,"count":4096}]})]:
    assert json.loads(call(a).stdout)==expected;n+=1
bad=[{"values":[{}]},{"values":[2**53]},{"values":["\ud800"]},{"length":1,"runs":[{"value":0,"count":2}]},{"length":2,"runs":[{"value":0,"count":1},{"value":0,"count":1}]},{"length":1,"runs":[{"value":0,"count":True}]},{"length":4096,"runs":[{"value":"x"*1024,"count":4096}]},{"length":1,"runs":[]}]
for a in bad:assert call(a).returncode==2
print(json.dumps({"positive":n,"refusals":len(bad)}))
