"""Literal typed matched abstract item comparison ledger."""
import csv,io,json,sys,hashlib
from pathlib import Path
from rank_sparse import audit,need,unique
PIN='9573fa5ed94ad245d4d12195cfeb10b24342a2910341712823a3c0bc37afec65'
FIELDS='kind scope id left_state left_raw left_exact right_state right_raw right_exact concordant discordant left_tie right_tie both_tie metric value'.split()
def export(d):
 need(hashlib.sha256(Path(__file__).with_name('rank_sparse.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 a=audit(d);buf=io.StringIO(newline='');w=csv.DictWriter(buf,FIELDS,lineterminator='\r\n',quoting=csv.QUOTE_ALL);w.writeheader()
 w.writerow(dict(kind='status',metric='status',value=a['status']))
 for k in ('declared_items','left_observed','right_observed','paired_items','declared_pairs','known_pairs','pair_coverage'):w.writerow(dict(kind='coverage',metric=k,value=a[k]))
 known=a['known'];scope='complete'if a['full']is not None else 'known_subset';counts={r['id']:r['counts']for r in known['items']}if known else {}
 def typed(side,r):return {side+'_state':r['state'],side+'_raw':'json:'+json.dumps(r['raw'],ensure_ascii=False,allow_nan=False)if 'raw'in r else '',side+'_exact':r.get('exact','')}
 for r in a['items']:
  i=r['id'];w.writerow(dict(kind='item',scope=scope if i in counts else 'unavailable',id=i,**typed('left',r['left']),**typed('right',r['right']),**counts.get(i,{})))
 if known:
  w.writerow(dict(kind='counts',scope=scope,**known['counts']))
  for k in ('pairs','tau_a','gamma','tau_b_sign','tau_b_squared','float_pair_disagreements'):w.writerow(dict(kind='metric',scope=scope,metric=k,value=known[k]))
 return buf.getvalue()
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
