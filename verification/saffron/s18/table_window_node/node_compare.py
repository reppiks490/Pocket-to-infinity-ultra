import json,random,subprocess
from fractions import Fraction as F
from table_window import evaluate
from sparse_table_window import sparse
def main():
    r=random.Random(1937);cases=[]
    for z in range(240):
        h,w=r.randrange(1,17),r.randrange(1,17);a=[[str(F(r.randrange(-8,9),r.randrange(1,9))) for _ in range(w)] for _ in range(h)];s=[[r.randrange(5) for _ in range(w)] for _ in range(h)];q=[]
        for _ in range(1+z%32):
            i,j=r.randrange(h),r.randrange(w);q.append([i,j,r.randrange(i+1,h+1),r.randrange(j+1,w+1)])
        cases.append(dict(table=a,states=s,windows=q))
    for i in range(60):cases.append(dict(table=[[str(999999999999-i),'1/999999999999',str(-999999999999+i)]],states=[[4,4,4]],windows=[[0,0,1,3]]))
    cases.append(dict(table=[['0']*16 for _ in range(16)],states=[[0]*16 for _ in range(16)],windows=[[0,0,16,16]]*32))
    got=json.loads(subprocess.check_output(['node','node_oracle.mjs'],input=json.dumps(cases).encode()));fields=windows=0
    for d,z in zip(cases,got,strict=True):
        a=d['table'];s=d['states'];q=d['windows'];x=evaluate(dict(table=a,windows=q))['windows'];cell=[[([{}, {'value':None},{'value':' '},{'value':False},{'value':a[i][j]}][s[i][j]]) for j in range(len(row))] for i,row in enumerate(a)]
        y=sparse(dict(table=cell,windows=q,places=2,mode='half_even'))['windows']
        for xx,yy,zz in zip(x,y,z,strict=True):
            expect=[xx['total'],xx['mean'],[yy['counts'][k] for k in ('absent','null','blank','invalid','observed')],yy['observed_cells'],yy['coverage'],yy['known_total'],yy['known_mean'],yy['total'],yy['mean']]
            assert expect==zz;fields+=13;windows+=1
    assert got[-1][0][5] is None
    return dict(cases=len(cases),windows=windows,exact_fields=fields,mismatches=0,node=subprocess.check_output(['node','--version']).decode().strip(),scope='Independent Node BigInt direct enumeration of abstract numeric table selections; no installed host, physical or predictive claim.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
