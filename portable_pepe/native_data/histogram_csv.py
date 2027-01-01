"""Literal aligned category ledger; exact scope, no spreadsheet evaluation."""
import csv,io,json,sys,hashlib
from pathlib import Path
from histogram_coverage import audit,need,unique
PIN='fef859c3cf8dc4e3393d52d249bfc75d50842e3f14dc9ac66163c38fdfad8fb9'
FIELDS='kind scope id side left_state left_raw left_count right_state right_raw right_count left_share right_share count_difference share_difference metric metric_value'.split()
def export(d):
 need(hashlib.sha256(Path(__file__).with_name('histogram_coverage.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 a=audit(d);buf=io.StringIO(newline='');w=csv.DictWriter(buf,FIELDS,lineterminator='\r\n',quoting=csv.QUOTE_ALL);w.writeheader()
 def rec(**x):w.writerow(x)
 def raw(s):return 'json:'+json.dumps(s['raw'],ensure_ascii=False,allow_nan=False)if 'raw'in s else ''
 rec(kind='status',scope=a['status'])
 for side in ('left','right'):
  for k,v in a[side].items():rec(kind='coverage',side=side,metric=k,metric_value=v)
 for k in ('paired','paired_fraction'):rec(kind='coverage',metric=k,metric_value=a[k])
 known=a['known'];scope='complete' if a['full']is not None else 'known_subset' if known else 'unavailable';bins={b['id']:b for b in known['bins']}if known else {}
 if known:
  for k in ('left_total','right_total','raw_overlap','raw_union_mass','raw_jaccard','total_variation','share_overlap'):rec(kind='summary',scope=scope,metric=k,metric_value=known[k])
 for r in a['rows']:
  l,q=r['left'],r['right'];b=bins.get(r['id']);rec(kind='category',id=r['id'],scope=scope if b else 'unavailable',left_state=l['state'],left_raw=raw(l),left_count=l.get('exact',''),right_state=q['state'],right_raw=raw(q),right_count=q.get('exact',''),left_share=b['left_share']if b else '',right_share=b['right_share']if b else '',count_difference=b['count_difference']if b else '',share_difference=b['share_difference']if b else '')
 return buf.getvalue()
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
