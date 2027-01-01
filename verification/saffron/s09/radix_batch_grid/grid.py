"""Independent maximum literal radix batch reconciliation."""
import csv,io,json,hashlib
from fractions import Fraction as F
from pathlib import Path
PINS={'radix_round.py':'48b1692703e3bf4f4687470e86fb343a20db288d71a2f10545a0f2c7bd2be480','radix_expand.py':'884181916e8a1ddaba4f89bb6da6ac1b638c82c8d635c166a12e5628c308e85b','radix_sparse.py':'a75e6abc55f5ac6e0c3d4f572d12e69b92353aa73aa5ac28e0a81ffe3a56c2ec','radix_csv.py':'f7d0960bcc1084c35cbe23707619dbdca35add7b703862ec6a93e3f3100b14ad'}
def parse(raw):
 r=csv.DictReader(io.StringIO(raw,newline=''));assert r.fieldnames=='kind id state raw exact status text digits nonrepeating repeat value error bound metric metric_value detail'.split();a=list(r);assert all(len(x)==16 and None not in x.values()for x in a);return a
def verify(raw):
 r=parse(raw);assert len(r)==208
 def metrics(kind):return {x['metric']:x['metric_value']for x in r if x['kind']==kind}
 assert metrics('coverage')=={'declared':'64','observed':'64','coverage':'1'};assert metrics('expansion_count')=={'terminating':'0','repeating':'0','truncated':'64'}
 t=10**128;q,rem=divmod(t,131);s=str(q).zfill(128)
 for i in range(64):
  sign=-1 if i%2 else 1;inp,e,rr=r[16+i*3:19+i*3]
  x=F(sign,131);v=F(sign*q,t);out=F(sign,100)
  assert (inp['kind'],inp['id'],inp['state'],inp['raw'],inp['exact'])==('input',str(i),'observed','json:'+json.dumps(str(x)),str(x))
  assert (e['kind'],e['status'],e['digits'],e['repeat'],e['text'],e['value'],e['error'],e['bound'])==('expansion','truncated',s,'',('-'if sign<0 else '')+'0.'+s+'…',str(v),str(x-v),str(F(1,t)))
  assert json.loads(e['detail'][5:])==dict(integer='0',sign='-'if sign<0 else '',remaining_numerator=str(rem),denominator='131')
  assert (rr['kind'],rr['text'],rr['value'],rr['error'])==('rounding',('-'if sign<0 else '')+'0.01',str(out),str(out-x));assert json.loads(rr['detail'][5:])==dict(scaled_integer=str(sign),tie=False)
 return len(r)*16
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from radix_csv import export
 d=dict(rows=[dict(id=str(i),value=str(F((-1)**i,131)))for i in range(64)],base=10,max_digits=128,places=2,mode='half_even');raw=export(d);cells=verify(raw)
 for bad in (raw.replace('"truncated"','"repeating"',1),raw.replace('"0.01"','"0.02"',1)):
  assert bad!=raw
  try:verify(bad)
  except AssertionError:pass
  else:raise AssertionError('alteration missed')
 r=parse(export({**d,'rows':[dict(id='a',value='💡,\r\n"'),dict(id='b',value=None),dict(id='c',value=False),dict(id='d',value='-0'),dict(id='e')]}));q=[x for x in r if x['kind']=='input'];assert [x['state']for x in q]==['invalid','null','invalid','observed','absent'];assert q[0]['raw']=='json:'+json.dumps('💡,\r\n"',ensure_ascii=False)and q[1]['raw']=='json:null'and q[2]['raw']=='json:false'and q[3]['raw']=='json:"-0"'and q[3]['exact']=='0';assert len([x for x in r if x['kind']=='rounding'])==1
 print(json.dumps(dict(data_rows=208,columns=16,field_positions=cells,inputs=64,verified_prefix_digits=8192,alterations_detected=2,typed_sparse=True,sha256=hashlib.sha256(raw.encode()).hexdigest(),scope='Actual isolated Python; no Office or domain application'),sort_keys=True,indent=2))
if __name__=='__main__':main()
