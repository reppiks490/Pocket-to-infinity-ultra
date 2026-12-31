"""Independent typed parsing for long rational worksheet CSV output."""
import csv,hashlib,io,json,pathlib,subprocess,sys
root=pathlib.Path(sys.argv[1])
pins={"weighted_trim.py":"b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558","trim_csv.py":"feb5df5eee5d1b22b59ba705a4d607ee113eb4c2f35c8e9267c63d7d44a96c95"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=15)
rows=[{"value":f"{(-1)**i*(i+1)}/{999999999989-2*i}","weight":f"{i+1}/{999999999937-2*i}"} for i in range(64)]
results=[]
for label,trim,pad in [("long_rationals","1/7",False),("near_half","499999999998/999999999999",False),("input_max","1/7",True)]:
    raw=json.dumps({"trim_each_tail":trim,"observations":rows},sort_keys=True).encode()
    if pad:raw+=b" "*(65536-len(raw))
    p=run("trim_csv.py",raw);q=run("weighted_trim.py",raw)
    assert p.returncode==q.returncode==0,(p.stderr,q.stderr)
    data=list(csv.reader(io.StringIO(p.stdout.decode("utf8"),newline=""),strict=True))
    assert data[0]==["kind","key","value","weight","retained_weight"]
    result={"bins":[]}
    for kind,k,v,w,r in data[1:]:
        assert all(not s.startswith(("=","+","-","@")) for s in (kind,k,v,w,r))
        if kind=="field":
            assert k not in result and v[:2] in ("i:","s:") and not w and not r
            result[k]=int(v[2:]) if v.startswith("i:") else v[2:]
        else:
            assert kind=="bin" and k.startswith("s:") and not v and w.startswith("r:") and r.startswith("r:")
            result["bins"].append({"value":k[2:],"weight":w[2:],"retained_weight":r[2:]})
    assert result==json.loads(q.stdout) and result["input_sha256"]==sha(raw)
    assert len(result["bins"])==64 and len(result["mean"])==1960
    results.append({"case":label,"rows":len(data)-1,"bins":64,"input_bytes":len(raw),"input_sha256":sha(raw),"csv_bytes":len(p.stdout),"csv_sha256":sha(p.stdout),"longest_cell":max(map(len,(cell for row in data for cell in row))),"exact_full_typed_reconstruction":True})
bad=raw+b" "
p=run("trim_csv.py",bad);assert p.returncode==2 and p.stdout==b""
print(json.dumps({"scope":"actual isolated fixed CSV source, independent strict parser, no spreadsheet execution","source_ref":"8f6bd1b78f63bbf5473eef2e70948487236e3860","pins":pins,"python":sys.version.split()[0],"results":results,"refusal":{"case":"one_byte_beyond_input_limit","input_bytes":len(bad),"reason":p.stderr.decode().strip()}},sort_keys=True,indent=2))
