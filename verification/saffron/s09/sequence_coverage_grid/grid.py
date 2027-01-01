"""Independent maximum typed coefficient ledger reconciliation."""
import csv,io,json,hashlib
from pathlib import Path
PINS={'sequence_product.py':'ade677864a888e4278fc1dfa3580204a352fa977a305b1a6a468924a8eb68a28','sequence_sparse.py':'93d1b2512e650cdfe91f7f5c1c16d09a84f64df8399c55bfb52d726c250d1159','sequence_csv.py':'ec3aacabd43524e10429c05700e8b1671aa1622d20bc7fb151d3847693203dd6'}
A=[10**18+i for i in range(32)];B=[(-1)**i for i in range(32)]
def parse(raw):
 r=csv.DictReader(io.StringIO(raw,newline=''));assert r.fieldnames=='kind side index state raw exact declared_pairs known_pairs coverage known_sum full status'.split();a=list(r);assert all(len(x)==12 and None not in x.values()for x in a);return a
def verify(raw):
 r=parse(raw);assert len(r)==128
 assert (r[0]['kind'],r[0]['declared_pairs'],r[0]['known_pairs'],r[0]['coverage'],r[0]['known_sum'],r[0]['full'],r[0]['status'])==('summary','1024','1024','1','0','0','complete')
 for side,vals in [('left',A),('right',B)]:
  x=[z for z in r if z['side']==side];assert len(x)==32
  for i,(q,v) in enumerate(zip(x,vals)):assert (q['kind'],q['index'],q['state'],q['raw'],q['exact'])==('input',str(i),'observed','json:'+json.dumps(str(v)),str(v))
 expected=[0]*63;n=[0]*63
 for i,a in enumerate(A):
  for j,b in enumerate(B):expected[i+j]+=a*b;n[i+j]+=1
 q=[z for z in r if z['kind']=='coefficient'];assert len(q)==63
 for i,(z,v,count)in enumerate(zip(q,expected,n)):
  assert (z['index'],z['known_sum'],z['full'],z['declared_pairs'],z['known_pairs'],z['coverage'],z['status'])==(str(i),str(v),str(v),str(count),str(count),'1','complete')
 return len(r)*12
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from sequence_csv import export
 raw=export(dict(left_count=32,right_count=32,left=dict(zip(map(str,range(32)),map(str,A))),right=dict(zip(map(str,range(32)),map(str,B)))));cells=verify(raw)
 for bad in (raw.replace('"1024","1024"','"1024","1023"',1),raw.replace('"complete"','"partial"',1)):
  assert bad!=raw
  try:verify(bad)
  except AssertionError:pass
  else:raise AssertionError('altered ledger accepted')
 r=parse(export(dict(left_count=5,right_count=1,left={'0':'💡,\r\n"','1':None,'2':False,'3':'-0'},right={'0':'1'})));a=[z for z in r if z['side']=='left'];q=[z for z in r if z['kind']=='coefficient']
 assert [x['state']for x in a]==['invalid','null','invalid','observed','absent'];assert a[0]['raw']=='json:'+json.dumps('💡,\r\n"',ensure_ascii=False) and a[3]['raw']=='json:"-0"' and a[3]['exact']=='0'
 assert [x['full']for x in q]==['','','','0',''] and [x['known_pairs']for x in q]==['0','0','0','1','0']
 print(json.dumps(dict(data_rows=128,columns=12,field_positions=cells,source_positions=64,coefficients=63,pair_products=1024,alterations_detected=2,typed_sparse=True,sha256=hashlib.sha256(raw.encode()).hexdigest(),scope='Actual isolated Python; no spreadsheet or other domain interpretation'),sort_keys=True,indent=2))
if __name__=='__main__':main()
