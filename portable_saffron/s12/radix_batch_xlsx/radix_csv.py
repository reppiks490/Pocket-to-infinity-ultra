"""Literal typed batch rational representation ledger."""
import csv,io,json,sys,hashlib
from pathlib import Path
from radix_sparse import audit,need,unique
PIN='a75e6abc55f5ac6e0c3d4f572d12e69b92353aa73aa5ac28e0a81ffe3a56c2ec'
FIELDS='kind id state raw exact status text digits nonrepeating repeat value error bound metric metric_value detail'.split()
def export(d):
 need(hashlib.sha256(Path(__file__).with_name('radix_sparse.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 a=audit(d);buf=io.StringIO(newline='');w=csv.DictWriter(buf,FIELDS,lineterminator='\r\n',quoting=csv.QUOTE_ALL);w.writeheader()
 def js(x):return 'json:'+json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True)
 w.writerow(dict(kind='status',status=a['status']))
 for k in ('base','max_digits','places','mode'):w.writerow(dict(kind='settings',metric=k,metric_value=a[k]))
 for k in ('declared','observed','coverage'):w.writerow(dict(kind='coverage',metric=k,metric_value=a[k]))
 for k,v in a['state_counts'].items():w.writerow(dict(kind='state_count',metric=k,metric_value=v))
 for k,v in a['expansion_counts'].items():w.writerow(dict(kind='expansion_count',metric=k,metric_value=v))
 for r in a['rows']:
  i=r['id'];e=r['expansion'];q=r['rounding'];w.writerow(dict(kind='input',id=i,state=r['state'],raw=js(r['raw'])if 'raw'in r else '',exact=e['exact']if e else ''))
  if e:
   w.writerow(dict(kind='expansion',id=i,status=e['status'],text=e['text'],digits=e['digits'],nonrepeating=e['nonrepeating'],repeat=e['repeat'],value=e['truncated_value'],error=e['error'],bound=e['error_bound'],detail=js({k:e[k]for k in ('integer','sign','remaining_numerator','denominator')})))
   w.writerow(dict(kind='rounding',id=i,text=q['text'],value=q['rounded'],error=q['error'],detail=js({k:q[k]for k in ('scaled_integer','tie')})))
 return buf.getvalue()
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
