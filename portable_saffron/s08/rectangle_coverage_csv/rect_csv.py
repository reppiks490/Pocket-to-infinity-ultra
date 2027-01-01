"""Literal abstract rectangle coordinate and coverage ledger."""
import csv,io,json,sys,hashlib
from pathlib import Path
from rect_sparse import audit,need,unique
PIN='eb24e2238f12c1a8a90f75de4d2103f318b2e965b0ff46ea9b831faf419f4f7e'
FIELDS='kind scope id coordinate state raw exact metric metric_value depth area status'.split()
def export(d):
 need(hashlib.sha256(Path(__file__).with_name('rect_sparse.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 a=audit(d);buf=io.StringIO(newline='');w=csv.DictWriter(buf,FIELDS,lineterminator='\r\n',quoting=csv.QUOTE_ALL);w.writeheader()
 def rec(**x):w.writerow(x)
 def raw(s):return 'json:'+json.dumps(s['raw'],ensure_ascii=False,allow_nan=False)if 'raw'in s else ''
 rec(kind='status',status=a['status'])
 for k in ('declared','valid','valid_fraction','observed_coordinates','declared_coordinates'):rec(kind='coverage',metric=k,metric_value=a[k])
 for r in a['rows']:
  for k,v in r['fields'].items():rec(kind='coordinate',id=r['id'],coordinate=k,state=v['state'],raw=raw(v),exact=v.get('exact',''),status=r['status'])
 known=a['known'];scope='complete'if a['full']is not None else 'known_subset'
 if known:
  for r in known['rectangles']:rec(kind='rectangle',scope=scope,id=r['id'],area=r['area'])
  for k in ('union_area','overlap_area','sum_area','uncovered_box_area','max_depth','float_endpoint_collision'):rec(kind='summary',scope=scope,metric=k,metric_value=known[k])
  for k,v in known['bounding_box'].items():rec(kind='summary',scope=scope,metric='box_'+k,metric_value=v)
  for r in known['depth_areas']:rec(kind='depth',scope=scope,depth=r['depth'],area=r['area'])
 return buf.getvalue()
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
