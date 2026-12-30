"""Fixed passive numeric operations; no network, files, or account actions."""
import math,json
ARITIES={'CUMIPMT':(6,), 'CUMPRINC':(6,), 'FV':(3,5), 'IPMT':(6,), 'MIRR':(3,), 'NPER':(3,4,5), 'PMT':(3,4,5), 'PPMT':(4,5,6), 'PV':(5,)}
def valid(c):
 if not c: raise ValueError("Invalid bounded annuity arithmetic")
def num(v):return type(v) in (int,float) and abs(v)<=1e12 and math.isfinite(v)
def rate(v):return num(v) and (v==0 or v>=1e-14) and v<=1
def integer(v,lo,hi):return num(v) and int(v)==v and lo<=v<=hi
def timing(v):return num(v) and v in (0,1)
def disc(r,n):return math.exp(-n*math.log1p(r))
def pva(r,n):return n if r==0 else -math.expm1(-n*math.log1p(r))/r
def fva(r,n):return n if r==0 else math.expm1(n*math.log1p(r))/r
def payment(r,n,pv,fv,due):return -(pv+fv*disc(r,n))/(pva(r,n)*(1+r*due))
def interest(r,k,n,pv,fv,due,pay):
 if r==0 or (due==1 and k==1):return 0
 rem=n-k+1
 before=-pay*pva(r,rem)*(1+r*due)-fv*disc(r,rem)
 return -before*r/(1+r*due)
def calculate(route,data):
 name=route[6:].upper() if type(route) is str and route.startswith('sheet.') else ''
 valid(name in ARITIES and route=='sheet.'+name.lower() and type(data) is dict and set(data)=={'args'} and type(data['args']) is list and len(data['args']) in ARITIES[name])
 a=data['args']
 valid(len(json.dumps(data,allow_nan=False,separators=(',',':')).encode())<=8192)
 if name=='MIRR':
  flows,fr,rr=a;valid(type(flows) is list and 2<=len(flows)<=64 and all(map(num,flows)) and any(x<0 for x in flows) and any(x>0 for x in flows) and rate(fr) and rate(rr))
  pos=sum(x*math.exp((len(flows)-1-j)*math.log1p(rr)) for j,x in enumerate(flows) if x>0)
  neg=sum(-x*disc(fr,j) for j,x in enumerate(flows) if x<0)
  valid(pos>0 and neg>0);value=math.expm1((math.log(pos)-math.log(neg))/(len(flows)-1))
 else:
  valid(all(map(num,a)) and rate(a[0]));r=a[0]
  if name=='NPER':
   _,pmt,pv,*rest=a;fv,due=(rest+[0,0])[:2];valid(timing(due))
   if r==0:valid(pmt!=0);value=-(pv+fv)/pmt
   else:
    den=pv*r+pmt*(1+r*due);valid(den!=0);delta=-(pv+fv)*r/den;valid(delta>-1);value=math.log1p(delta)/math.log1p(r)
   valid(0<value<=1200+1e-9)
  elif name in ('FV','PV','PMT'):
   _,n,x,*rest=a;y,due=(rest+[0,0])[:2];valid(integer(n,1,1200) and timing(due))
   if name=='FV':value=-(y*math.exp(n*math.log1p(r))+x*fva(r,n)*(1+r*due))
   elif name=='PV':value=-(y*disc(r,n)+x*pva(r,n)*(1+r*due))
   else:value=payment(r,n,x,y,due)
  elif name in ('IPMT','PPMT'):
   _,k,n,pv,*rest=a;fv,due=(rest+[0,0])[:2];valid(integer(n,1,1200) and integer(k,1,n) and timing(due))
   pay=payment(r,n,pv,fv,due);iv=interest(r,k,n,pv,fv,due,pay);value=iv if name=='IPMT' else pay-iv
  else:
   _,n,pv,start,end,due=a;valid(integer(n,1,1200) and pv>0 and integer(start,1,n) and integer(end,start,n) and timing(due))
   pay=payment(r,n,pv,0,due)
   vals=(interest(r,k,n,pv,0,due,pay) for k in range(int(start),int(end)+1))
   value=sum(v if name=='CUMIPMT' else pay-v for v in vals)
 valid(math.isfinite(value));return {'formula':name,'value':value}
