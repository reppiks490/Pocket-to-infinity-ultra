"""Exact typed CSV reconstruction plus independent Node BigInt allocated-column totals."""
import csv,hashlib,io,json,pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1]);pins={"signed_csv.py":"0e8e8d7e4d3968a6fbb66942f7a926bb0abd99bdd580b08253fbc0c4c644211e","unit_round.py":"9bd50aa79f2043951b298959de77b9c9a4e15508b4bd3171fd189c2f59e0691a","round_rows.py":"f8305ec7732e2bb3400d69f5869653213f1181f477f3eb075bece5ba084a9611"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=15)
def un(v):
    assert v[:2] in ("i:","s:")
    return int(v[2:]) if v[:2]=="i:" else v[2:]
header=["section","key","value","id","original_value","input_unit","normalized_value","round_input","allocated_units","rounded_value","independent_units","adjustment_units","exact_error_units"]
node_code="""const req=JSON.parse(require('node:fs').readFileSync(0,'utf8'));const a=req.map(x=>BigInt(x.slice(2)));console.log(JSON.stringify({sum:String(a.reduce((s,x)=>s+x,0n)),loss:a.filter(x=>BigInt(Number(x))!==x).length}));"""
results=[]
for name,vals in [("positive_max",["999999999999.99999999"]*512),("negative_max",["-999999999999.99999999"]*512),("cancel_max",["999999999999.99999999","-999999999999.99999999"]*255+["0.000001","-0.00000000"])]:
    raw=json.dumps({"dimension":"length","scale":6,"mode":"half_even","rows":[{"id":f"R{i}","value":v,"unit":"m"} for i,v in enumerate(vals)]},sort_keys=True).encode()
    p=run("signed_csv.py",raw);q=run("unit_round.py",raw);assert p.returncode==q.returncode==0,(p.stderr,q.stderr)
    records=list(csv.reader(io.StringIO(p.stdout.decode(),newline=""),strict=True));assert records[0]==header
    d={"normalized_rows":[],"rounding":{"rows":[]}};alloc=[]
    for line in records[1:]:
        assert len(line)==13 and not any(x.startswith(("=","+","-","@")) for x in line)
        s,k,v,*rest=line
        if s in ("metadata","summary"):
            assert not any(rest);dest=d if s=="metadata" else d["rounding"];assert k not in dest;dest[k]=un(v)
        elif s=="row":
            assert v=="" and un(k)==len(d["normalized_rows"]);a,b,c,e,g,h,i,j,l,m=map(un,rest)
            d["normalized_rows"].append({"id":a,"original_value":b,"input_unit":c,"normalized_value":e})
            d["rounding"]["rows"].append({"id":a,"input":g,"allocated_units":h,"rounded_value":i,"independent_units":j,"adjustment_units":l,"exact_error_units":m})
            alloc.append(line[8])
        else:raise AssertionError(s)
    assert d==json.loads(q.stdout) and len(alloc)==512
    target=d["rounding"]["rounded_total_units"]
    n=subprocess.run(["node","-e",node_code],input=json.dumps(alloc).encode(),capture_output=True,timeout=10);assert n.returncode==0,n.stderr
    a=json.loads(n.stdout);assert a["sum"]==str(target)
    # Some integers near 1e18 are exactly representable, but the floor/ceiling allocation includes non-representable ones.
    assert a["loss"]=={"positive_max":5,"negative_max":5,"cancel_max":0}[name] # cancellation rounds large values to exactly representable +/-1e18
    changed=alloc[:];changed[0]="i:"+str(un(changed[0])+1)
    assert sum(map(un,changed))!=target
    results.append({"case":name,"input_sha256":sha(raw),"csv_sha256":sha(p.stdout),"csv_bytes":len(p.stdout),"rows":512,"target_units":str(target),"max_allocated_digits":max(len(v[2:].lstrip("-")) for v in alloc),"number_conversion_loss_rows":a["loss"],"exact_bigint_sum":True,"altered_row_detected":True})
print(json.dumps({"scope":"actual isolated typed CSV and independent Node BigInt total; no spreadsheet app or product JS host","source_ref":"ab02dd407602014bbbbaa413e18e802ff59d1fa4","pins":pins,"python":sys.version.split()[0],"node":subprocess.check_output(["node","--version"],text=True).strip(),"results":results},sort_keys=True,indent=2))
