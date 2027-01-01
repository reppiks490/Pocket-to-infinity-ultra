"""Exact pair-order comparison of explicitly matched abstract items."""
import json,re,sys,itertools
from fractions import Fraction as F
R=re.compile(r'-?(?:0|[1-9][0-9]{0,23})(?:/[1-9][0-9]{0,23})?\Z');ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,31}\Z')
KINDS=('concordant','discordant','left_tie','right_tie','both_tie')
def need(c,m):
 if not c:raise ValueError(m)
def rational(v):need(type(v)is str and R.fullmatch(v),'bounded rational string');return F(v)
def ident(v):need(type(v)is str and ID.fullmatch(v),'bounded identifier');return v
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d,'duplicate key');d[k]=v
 return d
def classify(a,b,c,d):
 x=(a>b)-(a<b);y=(c>d)-(c<d)
 return 'concordant'if x*y>0 else 'discordant'if x*y<0 else 'both_tie'if x==y==0 else 'left_tie'if x==0 else 'right_tie'
def compare(d):
 need(type(d)is dict and set(d)=={'items'},'schema');v=d['items'];need(type(v)is list and 2<=len(v)<=64,'item bounds');rows=[];ids=set();nums=[]
 for r in v:
  need(type(r)is dict and set(r)=={'id','left','right'},'row schema');i=ident(r['id']);need(i not in ids,'duplicate id');ids.add(i);a,b=rational(r['left']),rational(r['right']);nums.append((a,b));rows.append(dict(id=i,left=str(a),right=str(b),counts=dict.fromkeys(KINDS,0)))
 counts=dict.fromkeys(KINDS,0);diff=0
 for i,j in itertools.combinations(range(len(nums)),2):
  a,c=nums[i];b,d=nums[j];k=classify(a,b,c,d);counts[k]+=1;rows[i]['counts'][k]+=1;rows[j]['counts'][k]+=1;diff+=classify(float(a),float(b),float(c),float(d))!=k
 n=len(nums)*(len(nums)-1)//2;C,D,L,R,B=(counts[k]for k in KINDS);s=C-D;den=(C+D+L)*(C+D+R);need(sum(counts.values())==n,'pair conservation')
 return dict(items=rows,counts=counts,pairs=n,tau_a=str(F(s,n)),gamma=str(F(s,C+D))if C+D else None,tau_b_sign=(s>0)-(s<0)if den else None,tau_b_squared=str(F(s*s,den))if den else None,float_pair_disagreements=diff,scope='Abstract matched-item ordering, no human ranking, causal, predictive or decision claim. Tau-b sign and square are exact representation, not its rounded value.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(compare(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
