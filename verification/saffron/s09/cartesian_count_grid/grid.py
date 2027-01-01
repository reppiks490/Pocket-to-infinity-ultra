"""Exact independent ledger grid oracle; use only the reviewed Saffron source."""
import csv,io,json,hashlib,sys
from fractions import Fraction
from pathlib import Path
PINS={'count_csv.py':'f150b1e630529b9689193f8d4c81c0f0138e32731fe154ae9a96ce6445ef5b23','count_coverage.py':'556330266ff6ecad462b6618c4161fdd22e63c65bcdb17ee5a852b515d9e00b9','count_composition.py':'2485b57f3c0eab788b5468e69a9295007917880ba7b35137ed15874d7ae0c32c'}
def verify(raw):
 r=list(csv.DictReader(io.StringIO(raw,newline='')))
 assert len(r)==1110 and all(len(x)==14 for x in r)
 bins=[x for x in r if x['kind']=='bin'];assert len(bins)==1024
 for i,x in enumerate(bins):
  assert (x['scope'],x['value'],x['count'],x['fraction'],x['cumulative'])==('complete',str(i),str(10**24),'1/1024',str(Fraction(i+1,1024)))
 source=[x for x in r if x['kind']=='source'];assert len(source)==64
 for i,x in enumerate(source):
  assert (x['side'],x['index'],x['value'],x['count'],x['value_raw'],x['count_raw'])==('left' if i<32 else 'right',str(i%32),str(i*32 if i<32 else i-32),'1000000000000','json:'+json.dumps(str(i*32 if i<32 else i-32)),'json:"1000000000000"')
 return len(r)*14
def main():
 for f,h in PINS.items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h
 from count_csv import export
 d={'left':[{'value':str(i*32),'count':str(10**12)} for i in range(32)],'right':[{'value':str(i),'count':str(10**12)} for i in range(32)]}
 raw=export(d);cells=verify(raw)
 try:verify(raw.replace('"1/1024"','"1/1023"',1))
 except AssertionError:altered=True
 else:raise AssertionError('negative control failed')
 sparse={'left':[{'value':'-0','count':'0'},{'value':'💡,\r\n"','count':None},{'count':''},{'value':'1','count':'2'}],'right':[{'value':'2','count':'3'}]}
 rr=list(csv.DictReader(io.StringIO(export(sparse),newline='')));s=[x for x in rr if x['side']=='left' and x['kind']=='source']
 assert [(x['value_state'],x['value_raw'],x['count_state']) for x in s]==[('observed','json:"-0"','observed'),('invalid','json:'+json.dumps('💡,\r\n"',ensure_ascii=False),'null'),('absent','','blank'),('observed','json:"1"','observed')]
 assert len([x for x in rr if x['kind']=='bin' and x['scope']=='known_subset' and x['count']=='6'])==1
 try:export({'left':[{}]*33,'right':[{}]})
 except ValueError:refusal=True
 else:raise AssertionError('bound')
 print(json.dumps(dict(rows=1110,columns=14,field_positions=cells,composed_bins=1024,source_bins=64,altered_detected=altered,oversize_refused=refusal,sparse_states=4,sha256=hashlib.sha256(raw.encode()).hexdigest(),scope='actual isolated Python; no spreadsheet/native host'),sort_keys=True,indent=2))
if __name__=='__main__':main()
