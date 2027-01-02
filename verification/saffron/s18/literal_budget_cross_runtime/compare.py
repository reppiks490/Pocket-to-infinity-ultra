import json,subprocess,random,hashlib
from row_budget import plan
def run():
 r=random.Random(93);cases=[]
 for _ in range(200):
    h=r.randrange(0,10000);U=r.randrange(max(1,h),250001);L=r.randrange(1,128);n=r.randrange(1,513)
    cases.append(dict(header_units=h,row_units=[r.randrange(0,min(131072,U-h)+1) for _ in range(n)],row_limit=L,unit_limit=U))
 for rows,h,L,U in [([0]*512,0,127,1),([0,9,1],1,2,10),([131072],131072,1,250000),([0],0,1,1),([True],0,1,1),([1],0,0,1),([],0,1,1)]:
    cases.append(dict(header_units=h,row_units=rows,row_limit=L,unit_limit=U))
 raw=json.dumps(cases,separators=(',',':')).encode()
 a=json.loads(subprocess.run(['node','budget_oracle.mjs'],input=raw,check=True,capture_output=True).stdout)
 fields=refusals=parts=0
 for x,y in zip(cases,a,strict=True):
    try:p=plan(x);del p['scope']
    except ValueError:p=None;refusals+=1
    assert p==y
    if p is not None:parts+=len(p['parts']);fields+=len(p)-1+sum(len(v) for v in p['parts'])
 return dict(cases=len(cases),refusals=refusals,parts=parts,fields=fields,input_sha256=hashlib.sha256(raw).hexdigest(),mismatches=0,scope='Local Python and Node parsed integer vectors only; not raw JSON lexical parity, browser or installed host.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
