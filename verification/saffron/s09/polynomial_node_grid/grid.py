"""Independent maximum rational ledger and typed rows check."""
import csv,io,json,hashlib
from pathlib import Path
from fractions import Fraction as F
PINS={'poly_interp.py':'db94100a897655e112e5c5b96168de777d1b228fa87fdab2ef1e2d964a2e99bf','poly_coverage.py':'90f6215a4d794590878a23f41a0f6ab8e41e26e7cc3b7192026ff9d40030fd5b','poly_csv.py':'bfa1a41b2820c7fa3d83e8364ce2bdd9e702ba9d8e7b72ad2d10fd50324363f5'}
def verify(raw):
 r=list(csv.DictReader(io.StringIO(raw,newline='')));assert len(r)==96 and all(len(x)==13 for x in r)
 q=[x for x in r if x['kind']=='query'];assert len(q)==64
 for i,x in enumerate(q):
  t=F(i,42);assert (x['scope'],x['x'],x['y'],x['status'])==('complete',str(t),str(t**11),'node' if i%6==0 else 'interpolated')
 src=[x for x in r if x['kind']=='source'];co=[x for x in r if x['kind']=='coefficient'];assert len(src)==len(co)==12
 for i,x in enumerate(src):
  t=F(11-i,7);assert (x['x'],x['y'],x['x_raw'],x['y_raw'])==(str(t),str(t**11),'json:'+json.dumps(str(t)),'json:'+json.dumps(str(t**11)))
 for i,x in enumerate(co):assert F(x['x'])==F(i,7)
 for x in q:
  t=F(x['x']);val=F(0);product=F(1)
  for c in co:val+=F(c['coefficient'])*product;product*=t-F(c['x'])
  assert val==t**11
 return len(r)*13
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from poly_csv import export
 d={'points':[dict(x=str(F(i,7)),y=str(F(i,7)**11)) for i in range(11,-1,-1)],'queries':[str(F(i,42)) for i in range(64)]}
 raw=export(d);cells=verify(raw)
 try:verify(raw.replace('"interpolated"','"node"',1))
 except AssertionError:pass
 else:raise AssertionError('altered control not detected')
 a={'points':[{'x':'-0','y':'0'},{'x':'1','y':None},{'x':'2','y':'💡,\r\n"'},{}],'queries':['1/2']}
 r=list(csv.DictReader(io.StringIO(export(a),newline='')));s=[x for x in r if x['kind']=='source'];assert [(x['x_state'],x['y_state'])for x in s]==[('observed','observed'),('observed','null'),('observed','invalid'),('absent','absent')]
 assert s[0]['x_raw']=='json:"-0"' and s[2]['y_raw']=='json:'+json.dumps('💡,\r\n"',ensure_ascii=False)
 q=[x for x in r if x['kind']=='query'];assert len(q)==1 and q[0]['x_raw']=='json:"1/2"' and q[0]['status']=='unavailable'
 print(json.dumps(dict(rows=96,columns=13,field_positions=cells,source_nodes=12,coefficients=12,queries=64,altered_detected=True,unavailable_query_preserved=True,sha256=hashlib.sha256(raw.encode()).hexdigest(),scope='actual isolated Python, no spreadsheet/native host'),sort_keys=True,indent=2))
if __name__=='__main__':main()
