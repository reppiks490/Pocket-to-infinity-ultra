import itertools, json, pathlib, subprocess, sys
p=pathlib.Path(__file__).parent
def cli(obj):
    return subprocess.run([sys.executable,"-I","-B",str(p/"column_order.py")],input=json.dumps(obj),encoding="utf-8",capture_output=True,timeout=5)
row=[None,False,0,"e\u0301","é"]
checks=0
for order in itertools.permutations(range(5)):
    r=cli({"rows":[row],"order":list(order)})
    assert r.returncode==0
    actual=json.loads(r.stdout)
    assert actual=={"rows":[[row[i] for i in order]],"inverse_order":sorted(range(5),key=lambda i:order[i])}
    assert [type(v) for v in actual["rows"][0]]==[type(row[i]) for i in order]
    back=cli({"rows":actual["rows"],"order":actual["inverse_order"]})
    assert back.returncode==0 and json.loads(back.stdout)["rows"]==[row]
    checks+=2
bad=[{"rows":[[1,2]],"order":[0,0]},{"rows":[[1]],"order":[True]},{"rows":[[1]],"order":[1]},{"rows":[[1,2]],"order":[0]},{"rows":[[{}]],"order":[0]},{"rows":[[2**53]],"order":[0]},{"rows":[["\ud800"]],"order":[0]},{"rows":[[1]],"order":[]}]
for args in bad:
    assert cli(args).returncode==2
print(json.dumps({"positive":checks,"refused":len(bad),"purpose":"Positional column reordering and exact restoration including scalar type and Unicode distinction."}))
