import hashlib,json,random,subprocess
from pathlib import Path
assert hashlib.sha256(Path('capped_allocate.py').read_bytes()).hexdigest()=='daae3dcd71f6332344c65cb7593d4fabbf8056822310ad14b85bd826b6bcae42'
from capped_allocate import allocate
rng=random.Random(44118);cases=[]
for j in range(150):
 rows=[]
 for i in range(j%15):
  lo=rng.randrange(3);rows.append(dict(id=f'R{i:03}',weight=rng.randrange(1,100),minimum=lo,maximum=lo+rng.randrange(15)))
 total=rng.randint(sum(r['minimum'] for r in rows),sum(r['maximum'] for r in rows));rng.shuffle(rows);cases.append(dict(total=total,rows=rows))
cases.append(dict(total=10**12,rows=[dict(id=f'R{i:03}',weight=i+1,minimum=i,maximum=10**12) for i in range(500)]))
cases.extend([dict(total=-1,rows=[]),dict(total=1,rows=[]),dict(total=True,rows=[]),dict(total=0,rows=[dict(id='R',weight=0,minimum=0,maximum=1)]),dict(total=0,rows=[dict(id='R\n',weight=1,minimum=0,maximum=1)])])
node=json.loads(subprocess.run(['node','run_node.mjs'],input=json.dumps(cases),text=True,capture_output=True,check=True,timeout=30).stdout);ok=0;refused=0
for a,b in zip(cases,node):
 try:expected=dict(ok=True,result=allocate(a));ok+=1
 except ValueError:expected=dict(ok=False);refused+=1
 assert expected==b,(a,expected,b)
assert len(node)==len(cases)
print(json.dumps(dict(cases=len(cases),exact_reports=ok,agreed_refusals=refused,mismatches=0,maximum_items=500,maximum_total=10**12,scope='parsed safe integers, no lexical float parser parity'),indent=2,sort_keys=True))
