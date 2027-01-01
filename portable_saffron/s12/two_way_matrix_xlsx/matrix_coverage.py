"""Sparse ordinary abstract matrix coverage, no inferred zero or partial solve."""
import hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from matrix_round import round_matrix,fraction,integer,unique,need
PIN='199d634360f77fc6abc2756765d21f032467619d1d364d9da4d0dc7c1a70506e'
def state(r,k):
 if k not in r:return dict(state='absent')
 v=r[k]
 if v is None:return dict(state='null',raw=v)
 if type(v)is str and not v.strip():return dict(state='blank',raw=v)
 try:q=fraction(v)
 except ValueError:return dict(state='invalid',raw=v)
 return dict(state='observed',raw=v,exact=str(q))
def summarize(cells):
 obs=[F(c['exact'])for c in cells if c['state']=='observed'];n=len(obs);return dict(declared=len(cells),observed=n,coverage=str(F(n,len(cells))),known_total=str(sum(obs)) if obs else None,exact_total=str(sum(obs)) if n==len(cells) else None)
def audit(d):
 need(hashlib.sha256(Path(__file__).with_name('matrix_round.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 need(type(d)is dict and set(d)=={'columns','rows','row_targets','column_targets'},'schema');m,r=d['columns'],d['rows'];need(type(m)is int and 1<=m<=8 and type(r)is list and 1<=len(r)<=8,'dimensions')
 n=len(r);rt,ct=d['row_targets'],d['column_targets'];need(type(rt)is list and len(rt)==n and type(ct)is list and len(ct)==m,'targets');need(sum(map(integer,rt))==sum(map(integer,ct)),'target grand totals disagree')
 keys={str(i)for i in range(m)};cells=[]
 for row in r:
  need(type(row)is dict and set(row)<=keys,'row schema');cells.append([state(row,str(j))for j in range(m)])
 allcells=[c for row in cells for c in row];s=summarize(allcells);full=None
 if s['observed']==n*m:full=round_matrix(dict(matrix=[[c['raw']for c in row]for row in cells],row_targets=rt,column_targets=ct))
 return dict(s,cells=cells,row_coverage=[summarize(row)for row in cells],column_coverage=[summarize([row[j]for row in cells])for j in range(m)],row_targets=rt,column_targets=ct,status=full['status'] if full else 'unknown_incomplete',full=full,scope='Known subtotals only; missing is not zero, no partial rounding or real-world allocation.')
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');print(json.dumps(audit(json.loads(raw,object_pairs_hook=unique)),sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
