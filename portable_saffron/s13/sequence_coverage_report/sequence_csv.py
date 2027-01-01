"""Literal abstract coefficient coverage ledger, typed source fields."""
import csv,io,json,sys,hashlib
from fractions import Fraction as F
from pathlib import Path
from sequence_sparse import audit,need,unique
PIN='93d1b2512e650cdfe91f7f5c1c16d09a84f64df8399c55bfb52d726c250d1159'
FIELDS='kind side index state raw exact declared_pairs known_pairs coverage known_sum full status'.split()
def export(d):
 need(hashlib.sha256(Path(__file__).with_name('sequence_sparse.py').read_bytes()).hexdigest()==PIN,'dependency mismatch')
 a=audit(d);buf=io.StringIO(newline='');w=csv.DictWriter(buf,FIELDS,lineterminator='\r\n',quoting=csv.QUOTE_ALL);w.writeheader()
 w.writerow(dict(kind='summary',declared_pairs=a['declared_pairs'],known_pairs=a['known_pairs'],coverage=str(F(a['known_pairs'],a['declared_pairs'])),known_sum=a['known_sum'],full=a['full_sum'],status=a['status']))
 for side in ('left','right'):
  for r in a[side]:w.writerow(dict(kind='input',side=side,index=r['index'],state=r['state'],raw='json:'+json.dumps(r['raw'],ensure_ascii=False,allow_nan=False)if 'raw'in r else '',exact=r.get('exact','')))
 for r in a['coefficients']:w.writerow(dict(kind='coefficient',**r))
 return buf.getvalue()
if __name__=='__main__':
 try:
  raw=sys.stdin.read(65537);need(len(raw)<=65536,'input bound');sys.stdout.buffer.write(export(json.loads(raw,object_pairs_hook=unique)).encode('utf8'))
 except (ValueError,TypeError,RecursionError)as e:print(str(e),file=sys.stderr);raise SystemExit(2)
