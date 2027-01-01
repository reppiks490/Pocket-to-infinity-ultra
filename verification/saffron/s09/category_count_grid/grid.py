"""Independent exact high-magnitude aligned category ledger."""
import csv,io,json,hashlib
from pathlib import Path
from fractions import Fraction as F
PINS={'histogram_compare.py':'e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02','histogram_coverage.py':'fef859c3cf8dc4e3393d52d249bfc75d50842e3f14dc9ac66163c38fdfad8fb9','histogram_csv.py':'4f55966f054f9f78d4ca6940fdbc6521529f5f4efc59284788e189d8dbfa26b9'}
K=[f'c{i}'for i in range(128)];L=[10**18+i for i in range(128)];R=L[::-1];T=sum(L)
def verify(raw):
 r=list(csv.DictReader(io.StringIO(raw,newline='')));assert len(r)==148 and all(len(x)==16 for x in r);b=[x for x in r if x['kind']=='category'];assert len(b)==128
 for i,x in enumerate(b):
  l,q=L[i],R[i];assert (x['id'],x['scope'],x['left_count'],x['right_count'],x['left_raw'],x['right_raw'])==(K[i],'complete',str(l),str(q),'json:'+json.dumps(str(l)),'json:'+json.dumps(str(q)))
  assert F(x['left_share'])==F(l,T) and F(x['right_share'])==F(q,T) and F(x['share_difference'])==F(q-l,T) and int(x['count_difference'])==q-l
 s={x['metric']:x['metric_value']for x in r if x['kind']=='summary'}
 assert F(s['total_variation'])==F(sum(abs(l-q)for l,q in zip(L,R)),2*T)
 assert F(s['raw_jaccard'])==F(sum(map(min,zip(L,R))),sum(map(max,zip(L,R))))
 return len(r)*16
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from histogram_csv import export
 raw=export(dict(categories=K,left=dict(zip(K,map(str,L))),right=dict(zip(K,map(str,R)))));cells=verify(raw)
 try:verify(raw.replace('"complete","c0"','"known_subset","c0"',1))
 except AssertionError:pass
 else:raise AssertionError('altered scope not detected')
 d=dict(categories=['a','b','c','d'],left={'a':'0','b':'2','c':None,'d':'💡,\r\n"'},right={'a':'1','b':'1'});r=list(csv.DictReader(io.StringIO(export(d),newline='')));b=[x for x in r if x['kind']=='category'];assert [x['scope']for x in b]==['known_subset','known_subset','unavailable','unavailable'];assert b[0]['left_count']=='0' and b[2]['left_raw']=='json:null' and b[3]['left_raw']=='json:'+json.dumps('💡,\r\n"',ensure_ascii=False) and b[3]['right_state']=='absent';assert b[0]['share_difference']=='1/2'
 print(json.dumps(dict(rows=148,columns=16,field_positions=cells,categories=128,exact_share_checks=128,altered_detected=True,typed_sparse=True,sha256=hashlib.sha256(raw.encode()).hexdigest(),scope='actual isolated Python only; no spreadsheet execution'),sort_keys=True,indent=2))
if __name__=='__main__':main()
