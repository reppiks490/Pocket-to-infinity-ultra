"""Bounded integer table reconciliation and proportional apportionment; no external calls."""
from w14_data_audit import integer,fields

def crossfoot(a):
 fields(a,['matrix','reported_rows','reported_columns','reported_grand'])
 mat=a['matrix'];rr=a['reported_rows'];rc=a['reported_columns'];g=integer(a['reported_grand'],-400000000000,400000000000)
 if not isinstance(mat,list) or not 1<=len(mat)<=20 or not isinstance(mat[0],list) or not 1<=len(mat[0])<=20:raise ValueError('matrix')
 n,m=len(mat),len(mat[0]);values=[]
 for row in mat:
  if not isinstance(row,list) or len(row)!=m:raise ValueError('ragged')
  values.append([integer(x) for x in row])
 if not isinstance(rr,list) or len(rr)!=n or not isinstance(rc,list) or len(rc)!=m:raise ValueError('totals')
 rr=[integer(x,-20000000000,20000000000) for x in rr];rc=[integer(x,-20000000000,20000000000) for x in rc]
 rows=[sum(row) for row in values];cols=[sum(row[j] for row in values) for j in range(m)];grand=sum(rows)
 issues=[{'axis':'row','index':i,'expected':x,'reported':y,'difference':y-x} for i,(x,y) in enumerate(zip(rows,rr)) if x!=y]+[{'axis':'column','index':i,'expected':x,'reported':y,'difference':y-x} for i,(x,y) in enumerate(zip(cols,rc)) if x!=y]
 if grand!=g:issues.append({'axis':'grand','expected':grand,'reported':g,'difference':g-grand})
 return {'row_totals':rows,'column_totals':cols,'grand_total':grand,'reported_row_sum':sum(rr),'reported_column_sum':sum(rc),'reported_grand':g,'reported_totals_self_consistent':sum(rr)==sum(rc)==g,'issues':issues,'valid':not issues,'scope':'EXACT_SIGNED_INTEGER_CROSSFOOT_NO_ROUNDING_OR_REPAIR'}
def allocate(a):
 fields(a,['total','weights']);total=integer(a['total'],0,1000000);w=a['weights']
 if not isinstance(w,list) or not 1<=len(w)<=100:raise ValueError('weights')
 w=[integer(x,0,1000000) for x in w];s=sum(w)
 if not s:raise ValueError('zero total weight')
 q=[total*x//s for x in w];rem=[total*x%s for x in w];extra=total-sum(q);order=sorted(range(len(w)),key=lambda i:(-rem[i],i));picked=order[:extra];alloc=q[:]
 for i in picked:alloc[i]+=1
 assert sum(alloc)==total
 return {'total':total,'total_weight':s,'base_allocations':q,'remainder_numerators':rem,'remainder_denominator':s,'allocated_extra_indices':picked,'allocations':alloc,'scope':'LARGEST_REMAINDER_INTEGER_ALLOCATION_TIES_BY_INPUT_ORDER'}
