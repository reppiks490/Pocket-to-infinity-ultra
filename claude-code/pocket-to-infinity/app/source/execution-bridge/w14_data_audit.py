"""Original deterministic local data integrity audits (bounded integers only)."""
def integer(v,lo=-1000000000,hi=1000000000):
 if type(v) not in (int,float) or not lo<=v<=hi or int(v)!=v: raise ValueError('integer')
 return int(v)
def fields(a,names):
 if not isinstance(a,dict) or set(a)!=set(names):raise ValueError('fields')
def vector(v):
 if not isinstance(v,list) or not 1<=len(v)<=1000:raise ValueError('vector')
 return [integer(x) for x in v]
def sequence_grid_audit(a):
 fields(a,['values','origin','step','limit'])
 values=vector(a['values']);origin=integer(a['origin']);step=integer(a['step'],1,1000000000);limit=integer(a['limit'],1,100)
 issues=[]; counts={'duplicate':0,'backward':0,'off_grid':0,'gap':0};missing=0
 for i,x in enumerate(values):
  if (x-origin)%step:
   counts['off_grid']+=1;issues.append({'index':i,'kind':'off_grid'})
  if i:
   prev=values[i-1];d=x-prev
   if d<=0:
    k='duplicate' if d==0 else 'backward';counts[k]+=1;issues.append({'index':i,'kind':k})
   elif (prev-origin)%step==0 and (x-origin)%step==0 and d>step:
    n=d//step-1;missing+=n;counts['gap']+=1;issues.append({'index':i,'kind':'gap','missing':n})
 return {'count':len(values),'issue_counts':counts,'missing_grid_points_between_adjacent_aligned_values':missing,'issues':issues[:limit],'truncated':len(issues)>limit,'valid':not issues,'scope':'INPUT_ORDER_ADJACENT_GRID_CHECK_NO_REPAIR'}
def running_balance_audit(a):
 fields(a,['opening','movements','reported','limit'])
 opening=integer(a['opening']);movements=vector(a['movements']);reported=vector(a['reported']);limit=integer(a['limit'],1,100)
 if len(movements)!=len(reported):raise ValueError('length')
 balance=opening;issues=[]
 for i,(m,r) in enumerate(zip(movements,reported)):
  balance+=m
  if balance!=r:issues.append({'index':i,'expected':balance,'reported':r,'difference':r-balance})
 return {'count':len(movements),'closing_expected':balance,'closing_reported':reported[-1],'mismatch_count':len(issues),'mismatches':issues[:limit],'truncated':len(issues)>limit,'valid':not issues,'scope':'EXACT_INTEGER_UNITS_NO_FINANCIAL_ADVICE'}
