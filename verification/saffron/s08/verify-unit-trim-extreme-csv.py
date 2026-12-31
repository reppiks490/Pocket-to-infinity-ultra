"""Independent strict typed CSV readback of exact mixed-unit rational receipts."""
import csv,hashlib,io,json,pathlib,subprocess,sys
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1])
pins={"unit_csv.py":"d6c81978d95e0def146521ef3d41db217c8b26f6d9f0c0b19fcde5a416920064","unit_trim.py":"c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe","weighted_trim.py":"b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=20)
def decode(v):
    assert v[:2] in ("s:","i:")
    return int(v[2:]) if v[:2]=="i:" else v[2:]
def parse(raw):
    records=list(csv.reader(io.StringIO(raw.decode("utf8"),newline=""),strict=True))
    assert records[0]==["section","key","value","input_unit","normalized_value","weight","retained_weight"]
    out={"normalized_observations":[],"worksheet":{"bins":[]}}
    for row in records[1:]:
        assert len(row)==7 and not any(x.startswith(("=","+","-","@")) for x in row)
        s,k,v,u,n,w,z=row
        if s in ("metadata","worksheet"):
            assert not any((u,n,w,z))
            d=out if s=="metadata" else out["worksheet"]
            assert k not in d;d[k]=decode(v)
        elif s=="observation":
            assert z=="" and decode(k)==len(out["normalized_observations"])
            out["normalized_observations"].append({"input_value":decode(v),"input_unit":decode(u),"normalized_value":decode(n),"weight":decode(w)})
        elif s=="bin":
            assert not any((v,u,n))
            out["worksheet"]["bins"].append({"value":decode(k),"weight":decode(w),"retained_weight":decode(z)})
        else:raise AssertionError(s)
    canonical=io.StringIO(newline="");csv.writer(canonical,lineterminator="\r\n").writerows(records)
    assert canonical.getvalue().encode()==raw
    return out,records
vals=[F((-1)**i*(i+1),99999999977-2*i) for i in range(64)]
weights=[F(i+1,999999999937-2*i) for i in range(64)]
rows=[{"value":str(v*F(9,5) if i%3==1 else v),"unit":("C","F","K")[i%3],"weight":str(w)} for i,(v,w) in enumerate(zip(vals,weights))]
results=[]
for name,trim,pad in [("mixed_precision64","1/7",False),("near_half","499999999998/999999999999",False),("max_input","1/7",True)]:
    raw=json.dumps({"dimension":"temperature_difference","output_unit":"C","trim_each_tail":trim,"observations":rows},sort_keys=True).encode()
    if pad:raw+=b" "*(65536-len(raw))
    p=run("unit_csv.py",raw);q=run("unit_trim.py",raw);assert p.returncode==q.returncode==0,(p.stderr,q.stderr)
    r,records=parse(p.stdout);expected=json.loads(q.stdout)
    assert r==expected and r["input_sha256"]==sha(raw)
    assert len(r["normalized_observations"])==len(r["worksheet"]["bins"])==64
    assert F(r["worksheet"]["mean"])==sum(v*w for v,w in zip(vals,weights))/sum(weights)
    for a,v,w in zip(r["normalized_observations"],vals,weights):assert F(a["normalized_value"])==v and F(a["weight"])==w
    # Disconfirm a plausible silent value edit without changing syntax.
    changed=[x[:] for x in records];row=next(x for x in changed if x[:2]==["worksheet","mean"]);row[2]="s:0"
    buffer=io.StringIO(newline="");csv.writer(buffer,lineterminator="\r\n").writerows(changed)
    assert parse(buffer.getvalue().encode())[0]!=expected
    results.append({"case":name,"input_sha256":sha(raw),"input_bytes":len(raw),"csv_sha256":sha(p.stdout),"csv_bytes":len(p.stdout),"json_sha256":sha(q.stdout),"data_rows":len(records)-1,"observations":64,"bins":64,"longest_cell_chars":max(len(v) for row in records for v in row),"exact_typed_json":True,"altered_mean_detected":True})
p=run("unit_csv.py",raw+b" ");assert p.returncode==2 and p.stdout==b""
print(json.dumps({"scope":"actual isolated fixed source and independent CSV parser; no physical spreadsheet or Pocket host","source_ref":"bbd66c2b7932c887fcd51d2af519ae32e681e640","pins":pins,"python":sys.version.split()[0],"results":results,"oversize_refusal":p.stderr.decode().strip()},sort_keys=True,indent=2))
