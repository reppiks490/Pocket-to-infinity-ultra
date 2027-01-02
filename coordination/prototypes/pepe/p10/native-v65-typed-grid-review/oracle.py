"""Independent typed coordinate/order verifier for supplied literal grids."""
import json,random
from itertools import product
from grid_coordinates import evaluate
rng=random.Random(6504)
pool=[None,False,True,0,1,-1,2**53-1,-(2**53-1),"","0","false","é","e\u0301","雪","🧪","=1+1","\n","a\t\"b"]
dims=[(0,0),(0,64),(64,0),(1,1),(64,64),(1,64),(64,1)]+[(rng.randrange(65),rng.randrange(65)) for _ in range(128)]
checks=0;cells=0
def enc(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
for r,c in dims:
 g=[[rng.choice(pool) for _ in range(c)] for _ in range(r)]
 z=evaluate(dict(mode="long",rows=r,columns=c,grid=g))
 assert z['rows']==r and z['columns']==c and len(z['cells'])==r*c;checks+=3
 want=[dict(row=i,column=j,value=g[i][j]) for i,j in product(range(r),range(c))]
 assert enc(z['cells'])==enc(want);checks+=3*len(want)
 rng.shuffle(want)
 a=evaluate(dict(mode="wide",rows=r,columns=c,cells=want))
 assert a['rows']==r and a['columns']==c and enc(a['grid'])==enc(g);checks+=2+r*c;cells+=r*c
bad=[dict(mode='long',rows=1,columns=1,grid=[[1.0]]),dict(mode='long',rows=True,columns=1,grid=[[1]]),dict(mode='long',rows=65,columns=1,grid=[]),dict(mode='long',rows=1,columns=1,grid=[[2**53]]),dict(mode='long',rows=1,columns=1,grid=[['x'*257]]),dict(mode='long',rows=1,columns=1,grid=[['\ud800']]),dict(mode='wide',rows=1,columns=1,cells=[dict(row=1,column=0,value=0)]),dict(mode='wide',rows=1,columns=2,cells=[dict(row=0,column=0,value=0)]*2),dict(mode='wide',rows=1,columns=1,cells=[]),dict(mode='wide',rows=1,columns=1,cells=[dict(row=0,column=False,value=1)])]
for a in bad:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError(a)
print(json.dumps(dict(cases=len(dims),cells=cells,field_checks=checks,expected_refusals=len(bad),scope='bounded literal typed records; no formula evaluation or external data'),sort_keys=True))
