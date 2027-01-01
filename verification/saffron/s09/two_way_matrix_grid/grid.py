"""Independent maximum exact matrix ledger check."""
import csv,io,json,hashlib
from pathlib import Path
from fractions import Fraction as F
PINS={'matrix_round.py':'199d634360f77fc6abc2756765d21f032467619d1d364d9da4d0dc7c1a70506e','matrix_coverage.py':'330d5965fd1ab363f97642bc98ee536a30af4bbca05b267fcd43f4e2acc73dcf','matrix_csv.py':'92ec2104d6be75e41ee5ecc49ff5fa8bb6cd607f3811c3277a7bc5a391539207'}
V=F(1000000000000000001,2);T=V*8
def verify(raw):
 r=list(csv.DictReader(io.StringIO(raw,newline='')));assert len(r)==81 and all(len(x)==14 for x in r);s=r[0];assert s['rounded']==str(T*8) and s['target']==str(T*8) and s['known']==str(T*8)
 c=[x for x in r if x['kind']=='cell'];assert len(c)==64;rs=[0]*8;cs=[0]*8
 for k,x in enumerate(c):
  i,j=divmod(k,8);assert (x['row'],x['column'],x['state'],x['raw'],x['exact'])==(str(i),str(j),'observed','json:'+json.dumps(str(V)),str(V))
  z=int(x['rounded']);assert z in (V.numerator//V.denominator,-(-V.numerator//V.denominator));assert F(x['error'])==z-V;rs[i]+=z;cs[j]+=z
 assert rs==cs==[T]*8
 for kind in ('row_margin','column_margin'):
  a=[x for x in r if x['kind']==kind];assert len(a)==8
  for i,x in enumerate(a):assert x['target']==x['rounded']==x['exact']==x['known']==str(T) and x['coverage']=='1' and x['observed']==x['declared']=='8'
 return len(r)*14
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from matrix_csv import export
 d=dict(columns=8,rows=[{str(i):str(V) for i in range(8)}for _ in range(8)],row_targets=[str(T)]*8,column_targets=[str(T)]*8)
 raw=export(d);cells=verify(raw)
 try:verify(raw.replace('"1/2"','"1/3"',1))
 except AssertionError:pass
 else:raise AssertionError('altered error not detected')
 sparse=dict(columns=2,rows=[{'0':'0','1':None},{'1':'💡,\r\n"'}],row_targets=['0','1'],column_targets=['0','1']);r=list(csv.DictReader(io.StringIO(export(sparse),newline='')));c=[x for x in r if x['kind']=='cell'];assert [x['state']for x in c]==['observed','null','absent','invalid'];assert c[0]['exact']=='0' and c[3]['raw']=='json:'+json.dumps('💡,\r\n"',ensure_ascii=False);assert all(x['rounded']==''for x in r) and r[0]['known']=='0' and r[0]['exact']==''
 bad=dict(columns=2,rows=[{'0':'1/2','1':'0'},{'0':'0','1':'1/2'}],row_targets=['1','0'],column_targets=['0','1']);r=list(csv.DictReader(io.StringIO(export(bad),newline='')));assert r[0]['status']=='infeasible' and all(x['rounded']==''for x in r)
 print(json.dumps(dict(rows=81,columns=14,field_positions=cells,cells=64,margins=16,altered_detected=True,sparse_and_infeasible=True,sha256=hashlib.sha256(raw.encode()).hexdigest(),scope='actual isolated Python only; no spreadsheet execution'),sort_keys=True,indent=2))
if __name__=='__main__':main()
