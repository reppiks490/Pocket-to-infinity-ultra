"""Literal finite count coverage ledger. No spreadsheet evaluation."""
import csv,io,json,sys,hashlib
from pathlib import Path
from count_coverage import audit,need,unique
PIN='556330266ff6ecad462b6618c4161fdd22e63c65bcdb17ee5a852b515d9e00b9'
FIELDS='kind scope side index value_state value_raw value count_state count_raw count fraction cumulative metric metric_value'.split()
def export(d):
 need(hashlib.sha256(Path(__file__).with_name('count_coverage.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 a=audit(d);out=io.StringIO(newline='');w=csv.DictWriter(out,FIELDS,lineterminator='\r\n',quoting=csv.QUOTE_ALL);w.writeheader()
 def rec(**x):w.writerow(x)
 def raw(s):return 'json:'+json.dumps(s['raw'],ensure_ascii=False,allow_nan=False) if 'raw'in s else ''
 rec(kind='status',scope=a['full_status'])
 for side in ('left','right'):
  for k,v in a['coverage'][side].items():rec(kind='coverage',side=side,metric=k,metric_value=str(v))
  for r in a['rows'][side]:
   v,c=r['value'],r['count'];rec(kind='source',side=side,index=r['index'],value_state=v['state'],value_raw=raw(v),value=v.get('exact',''),count_state=c['state'],count_raw=raw(c),count=c.get('exact',''))
 if a['known'] is not None:
  k=a['known'];scope='complete' if a['full'] is not None else 'known_subset'
  for metric in ('left_total','right_total','total','mean','variance','left_zero_bins','right_zero_bins','left_float_value_collision','right_float_value_collision'):rec(kind='summary',scope=scope,metric=metric,metric_value=str(k[metric]))
  for i,b in enumerate(k['bins']):rec(kind='bin',scope=scope,index=i,value=b['value'],count=b['count'],fraction=b['fraction'],cumulative=b['cumulative_fraction'])
 return out.getvalue()
if __name__=='__main__':
 try:
  raw=sys.stdin.read(500001);need(len(raw)<=500000,'input bound');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode('utf-8'))
 except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
