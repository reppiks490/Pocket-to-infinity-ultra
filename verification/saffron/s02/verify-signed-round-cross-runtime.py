"""Compare exact signed rounding across reviewed Python and independent Node BigInt oracle."""
import hashlib,json,pathlib,random,subprocess,sys
root=pathlib.Path(sys.argv[1]);oracle=pathlib.Path(sys.argv[2])
pin="f8305ec7732e2bb3400d69f5869653213f1181f477f3eb075bece5ba084a9611"
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"round_rows.py").read_bytes())==pin
rng=random.Random(311);cases=[]
def add(v,s,m):cases.append({"scale":s,"mode":m,"rows":[{"id":f"R{i}","value":x} for i,x in enumerate(v)]})
for scale in range(7):
    for mode in ("half_even","half_away"):
        for _ in range(8):
            vals=[("-" if rng.randrange(2) else "")+str(rng.randrange(10**12))+"."+str(rng.randrange(10**8)).zfill(8) for _ in range(rng.randrange(2,10))]
            add(vals,scale,mode)
        add(["-0.5","0.5","-1.5","2.5"],scale,mode)
add(["999999999999.99999999"]*256+["-999999999999.99999999"]*256,6,"half_even")
raw=json.dumps(cases,sort_keys=True,separators=(",",":")).encode()
node=subprocess.run(["node",str(oracle)],input=raw,capture_output=True,timeout=20);assert node.returncode==0,node.stderr
expected=json.loads(node.stdout);actual=[]
for a in cases:
    p=subprocess.run([sys.executable,"-B",str(root/"round_rows.py")],input=json.dumps(a).encode(),capture_output=True,timeout=5);assert p.returncode==0,p.stderr
    d=json.loads(p.stdout);actual.append({"target":str(d["rounded_total_units"]),"allocated":[str(x["allocated_units"]) for x in d["rows"]],"independent":[str(x["independent_units"]) for x in d["rows"]],"adjustment":[str(x["adjustment_units"]) for x in d["rows"]]})
assert actual==expected
bad=json.loads(node.stdout);bad[0]["allocated"][0]=str(int(bad[0]["allocated"][0])+1);assert bad!=actual
print(json.dumps({"scope":"actual isolated reviewed Python and independent Node BigInt oracle; no installed host","source_ref":"4f97175024a8d310634d7a6152676d4319a91b52","source_sha256":pin,"oracle_sha256":sha(oracle.read_bytes()),"case_count":len(cases),"row_count":sum(len(a["rows"]) for a in cases),"largest_integer_digits":max(len(s.lstrip("-")) for a in actual for s in a["allocated"]),"input_sha256":sha(raw),"result_sha256":sha(json.dumps(actual,sort_keys=True,separators=(",",":")).encode()),"changed_allocation_detected":True,"python":sys.version.split()[0],"node":subprocess.check_output(["node","--version"],text=True).strip()},indent=2,sort_keys=True))
