"""Exact documented tie order and reversible view-only sorting of typed CSV."""
import csv,hashlib,io,itertools,json,pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1]);pins={"signed_csv.py":"0e8e8d7e4d3968a6fbb66942f7a926bb0abd99bdd580b08253fbc0c4c644211e","unit_round.py":"9bd50aa79f2043951b298959de77b9c9a4e15508b4bd3171fd189c2f59e0691a","round_rows.py":"f8305ec7732e2bb3400d69f5869653213f1181f477f3eb075bece5ba084a9611"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=5)
def csv_bytes(rows):
    b=io.StringIO(newline="");csv.writer(b,lineterminator="\r\n").writerows(rows);return b.getvalue().encode()
rows=[{"id":"A","unit":"mm","value":"5"},{"id":"B","unit":"cm","value":"0.5"},{"id":"C","unit":"m","value":"0.005"},{"id":"Adjustment","unit":"mm","value":"-4"}]
results=[]
for perm in itertools.permutations(rows):
    raw=json.dumps({"dimension":"length","scale":2,"mode":"half_away","rows":list(perm)},sort_keys=True).encode()
    p=run("signed_csv.py",raw);q=run("unit_round.py",raw);assert p.returncode==q.returncode==0
    d=json.loads(q.stdout);r=d["rounding"]
    winner=next(x["id"] for x in perm if x["id"]!="Adjustment")
    expected={x["id"]:int(x["id"]==winner) for x in perm}
    assert {x["id"]:x["allocated_units"] for x in r["rows"]}==expected and r["rounded_total_units"]==1 and r["independent_total_units"]==3
    records=list(csv.reader(io.StringIO(p.stdout.decode(),newline=""),strict=True));prefix=[x for x in records if x[0]!="row"];data=[x for x in records if x[0]=="row"]
    assert [x[3][2:] for x in data]==[x["id"] for x in perm]
    assert {x[3][2:]:int(x[8][2:]) for x in data}==expected
    # Sort for viewing by ID; restore original ordinal before reserialization.
    view=sorted(data,key=lambda x:x[3]);restore=sorted(view,key=lambda x:int(x[1][2:]));assert csv_bytes(prefix+restore)==p.stdout
    changed=csv_bytes(prefix+view)!=p.stdout
    results.append({"order":[x["id"] for x in perm],"winning_id":winner,"rounded_total_units":1,"independent_total_units":3,"input_sha256":sha(raw),"csv_sha256":sha(p.stdout),"view_sorted_bytes_changed":changed,"restored_original_bytes":True})
assert {x["winning_id"] for x in results}=={"A","B","C"}
assert len({x["csv_sha256"] for x in results})==24
print(json.dumps({"scope":"actual isolated tie order and view sorting, not spreadsheet app or Pocket host","source_ref":"ab02dd407602014bbbbaa413e18e802ff59d1fa4","source_pins":pins,"results":results,"cases":len(results),"sort_changes_bytes":sum(x["view_sorted_bytes_changed"] for x in results),"python":sys.version.split()[0]},sort_keys=True,indent=2))
