"""Independent set and interval mutation checks for numeric receipts."""
import itertools,random,json
from budget_reconcile import reconcile
from sparse_part_coverage import coverage
def reference(b,obs):
 n=len(b['row_units']); sets=[set(range(p['start'],p['end_exclusive'])) if 0<=p['start']<p['end_exclusive']<=n else set() for p in obs]
 missing=[i for i in range(n) if not any(i in s for s in sets)]
 overlap=[i for i in range(n) if sum(i in s for s in sets)>1]
 ordered=len(obs)>0 and obs[0]['start']==0 and obs[-1]['end_exclusive']==n and all(x['end_exclusive']==y['start'] for x,y in zip(obs,obs[1:]))
 valid=ordered and all(p['part']==i+1 and 0<len(s)==p['data_rows']<=b['row_limit'] and p['literal_units']==b['header_units']+sum(b['row_units'][j] for j in s)<=b['unit_limit'] for i,(p,s) in enumerate(zip(obs,sets)))
 feasible=not missing and not overlap and valid
 greedy=[];i=0
 while i<n:
    choices=[j for j in range(i+1,min(i+b['row_limit'],n)+1) if b['header_units']+sum(b['row_units'][i:j])<=b['unit_limit']]
    j=max(choices);greedy.append(dict(part=len(greedy)+1,start=i,end_exclusive=j,data_rows=j-i,literal_units=b['header_units']+sum(b['row_units'][i:j])));i=j
 return missing,overlap,feasible,feasible and obs==greedy,greedy
def run():
 cases=coverage_cases=bad_count=naive=0
 rng=random.Random(941)
 for v in itertools.product(range(3),repeat=5):
    b=dict(header_units=1,row_units=list(v),row_limit=2,unit_limit=4)
    _,_,_,_,parts=reference(b,[])
    variants=[parts,parts[::-1],parts[:1]+parts[2:],parts+parts[-1:],[]]
    for i in range(len(parts)):
      for k in ('literal_units','data_rows','start','end_exclusive','part'):
        obs=[dict(x) for x in parts];obs[i][k]+=1;variants.append(obs)
    for obs in variants:
      m,o,f,c,_=reference(b,obs);r=reconcile(dict(budget=b,observed_parts=obs))
      assert (r['missing_rows'],r['overlapping_rows'],r['feasible_ordered'],r['canonical_match'])==(m,o,f,c)
      cases+=1;bad_count+=not f
      naive+=sum(x['data_rows'] for x in obs)==5 and not f
    for mask in range(1<<len(parts)):
      slots=[dict(receipt=p) if mask>>i&1 else {} for i,p in enumerate(parts)]
      a=coverage(dict(budget=b,slots=slots));total=sum(p['data_rows'] for i,p in enumerate(parts) if mask>>i&1)
      assert a['matched_rows']==total and a['full_canonical_match']==(mask==(1<<len(parts))-1)
      coverage_cases+=1
 return dict(receipt_cases=cases,infeasible_cases=bad_count,naive_count_only_false_pass=naive,sparse_masks=coverage_cases,mismatches=0,scope='Independent finite set coverage and canonical interval oracle; numeric receipts only, not workbook content.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
