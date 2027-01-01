from pathlib import Path
import csv,io,json,hashlib
PINS={'linear_system.py':'be85cd349a0cadad6368a4c11a7d2692b7efceab3730e63847cd3cdf50ec77a5','system_coverage.py':'ac3ea314e03e508aa2108a033b9fee044c843a0b1da91936a391eea979966c06','system_csv.py':'6702ee7f5958b4c6bcd48d1a1e17383b923d16212b50cc58f83a1787fdeb755b'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from system_csv import export,verify
def grid(d):
 b=export(d);assert b==export(d) and verify(d,b);g=list(csv.reader(io.StringIO(b,newline=''),strict=True));assert g[0]==['kind','row','column','state','raw','exact','value'] and all(len(r)==7 for r in g)
 rows=[dict(zip(g[0],r)) for r in g[1:]];return b,rows
def kind(rows,k):return [r for r in rows if r['kind']==k]
def val(r):return r['exact'][6:]
zero=dict(columns=12,equations=[dict(coefficients={str(j):'0' for j in range(12)},rhs='0') for i in range(12)])
b,rows=grid(zero);assert len(rows)==638
for k,n in [('summary',14),('cell',156),('reduced',156),('transform',144),('nullspace',144),('particular',12),('residual',12)]:assert len(kind(rows,k))==n
for k in ('cell','reduced','particular','residual'):assert all(val(r)=='0' for r in kind(rows,k))
for k in ('transform','nullspace'):
 for r in kind(rows,k):assert val(r)==str(int(r['row']==r['column']))
# Six independent rows with six free columns plus six incomplete rows.
sparse=dict(columns=12,equations=[])
for i in range(12):
 if i%2==0:sparse['equations'].append(dict(coefficients={str(j):str(int(j==i//2)) for j in range(12)},rhs=str(i//2+1)))
 else:sparse['equations'].append(dict(coefficients={'0':'🐍'*128+',\r\n=raw','1':-0.0,'2':None},rhs='0'))
c,s=grid(sparse);assert len(s)==374
summary={r['row']:json.loads(r['value'][5:]) for r in kind(s,'summary')};assert summary['full_status']=='unknown_incomplete' and summary['complete_indices']==list(range(0,12,2)) and summary['rank']==6
for i,r in enumerate(kind(s,'cell')):
 row,col=divmod(i,13);assert r['row']==f'exact:{row}' and r['column']==('rhs' if col==12 else f'exact:{col}')
 if row%2:assert r['state']==('invalid' if col<2 else 'null' if col==2 else 'observed' if col==12 else 'absent')
 if row%2 and col==1:assert r['raw']=='json:-0.0'
assert [val(r) for r in kind(s,'particular')]==[str(i+1) if i<6 else '0' for i in range(12)]
for r in kind(s,'transform'):assert val(r)==str(int(int(r['row'][6:])*2==int(r['column'][6:])))
for r in kind(s,'nullspace'):assert val(r)==str(int(int(r['row'][6:])+6==int(r['column'][6:])))
for altered in (c.replace('exact:0','exact:9',1),c.replace('\r\n','\n')):
 try:verify(sparse,altered)
 except ValueError:pass
 else:raise AssertionError('changed bytes accepted')
try:export(dict(columns=13,equations=[]))
except ValueError:pass
else:raise AssertionError('limit')
print(json.dumps(dict(pins=PINS,max_data_rows=len(rows),columns=7,max_cells=len(rows)*7,source_cells=156,zero_nullspace_vectors=12,sparse_data_rows=len(s),sparse_complete_equations=6,zero_sha256=hashlib.sha256(b.encode()).hexdigest(),sparse_sha256=hashlib.sha256(c.encode()).hexdigest(),altered_bytes=2,limit_refused=True,deterministic=True,scope='Ordinary equality evidence, no actual Office or host.'),sort_keys=True,indent=2))
