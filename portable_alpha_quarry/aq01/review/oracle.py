import hashlib, io, json, pathlib, random, subprocess, sys, zipfile
PIN="0871c25f626747434e3a511b4616d20eb867f80f9def361d62173a466dfa3f1d"
SRC="df23a59112ed31032bc5696e318232d895eff8e2cfbe8f01571b7e4596c0d7c1"
p=pathlib.Path(sys.argv[1]); b=p.read_bytes(); assert hashlib.sha256(b).hexdigest()==PIN
with zipfile.ZipFile(io.BytesIO(b)) as z:
 assert z.testzip() is None
 names=z.namelist(); assert len(names)==7
 src=[n for n in names if n.endswith("identifiers.py")]; assert len(src)==1
 data=z.read(src[0]); assert hashlib.sha256(data).hexdigest()==SRC
 out=p.parent/"reviewed-identifiers.py"; out.write_bytes(data)
rng=random.Random(20261231)
def val(c):return 10 if c=="X" else int(c)
def valid(kind,s):
 d=list(map(val,s))
 if kind=="isbn10" or kind=="issn":
  return sum((len(d)-i)*v for i,v in enumerate(d))%11==0
 if kind=="isbn13":
  return sum(v*(1+2*(i%2)) for i,v in enumerate(d))%10==0
 # For ISO 7064 MOD 11-2, weighted full sequence modulo 11 must be 1.
 return sum(v*pow(2,len(d)-1-i,11) for i,v in enumerate(d))%11==1
rows=[]; expected=[]; kinds={"isbn10":9,"isbn13":12,"issn":7,"orcid":15}
for kind,n in kinds.items():
 for i in range(125):
  body="".join(str(rng.randrange(10)) for _ in range(n))
  if kind=="isbn13":body=("978" if i%2==0 else "979"+str(rng.randrange(1,10)))+body[3 if i%2==0 else 4:]
  for check in "0123456789"+("X" if kind!="isbn13" else ""):
   s=body+check; rows.append({"kind":kind,"value":s});expected.append(valid(kind,s))
actual=[]
for i in range(0,len(rows),500):
 proc=subprocess.run([sys.executable,"-I","-B",str(out)],input=json.dumps(rows[i:i+500]).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=True)
 assert not proc.stderr
 actual.extend(x["valid"] for x in json.loads(proc.stdout))
assert len(actual)==len(expected)
mismatches=sum(a!=e for a,e in zip(actual,expected))
receipt={"candidate_head":"d71f798a436df1fcd59590ab938a480cc6ed35ad","source_sha256":SRC,"zip_sha256":PIN,"seed":20261231,"synthetic_bodies_per_kind":125,"tested_rows":len(rows),"expected_valid":sum(expected),"expected_invalid":len(expected)-sum(expected),"mismatches":mismatches,"python":sys.version.split()[0],"oracle":"whole-symbol modular congruence; no external identity lookup"}
print(json.dumps(receipt,sort_keys=True));assert mismatches==0
