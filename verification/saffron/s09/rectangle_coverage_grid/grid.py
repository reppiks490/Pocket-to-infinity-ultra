"""Independent boundary reconciliation of the abstract rectangle ledger."""
import csv,io,json,hashlib
from pathlib import Path
PINS={'rectangle_coverage.py':'6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73','rect_sparse.py':'eb24e2238f12c1a8a90f75de4d2103f318b2e965b0ff46ea9b831faf419f4f7e','rect_csv.py':'2d11e4a6c7a294bb99eadfebe23ea580a5638bf3a56a9be51da14a3887b0a581'}
O=10**18;KEYS='x0 y0 x1 y1'.split()
def rows(raw):
 r=csv.DictReader(io.StringIO(raw,newline=''))
 assert r.fieldnames=='kind scope id coordinate state raw exact metric metric_value depth area status'.split()
 out=list(r);assert all(len(x)==12 and None not in x.values()for x in out);return out
def verify(raw):
 r=rows(raw);assert len(r)==210
 coords=[x for x in r if x['kind']=='coordinate'];assert len(coords)==128
 for i in range(32):
  for k,v,x in zip(KEYS,[O+2*i]*2+[O+2*i+1]*2,coords[i*4:i*4+4]):
   assert (x['id'],x['coordinate'],x['state'],x['raw'],x['exact'],x['status'])==(f'r{i}',k,'observed','json:'+json.dumps(str(v)),str(v),'valid')
 areas=[x for x in r if x['kind']=='rectangle'];assert [(x['id'],x['scope'],x['area'])for x in areas]==[(f'r{i}','complete','1')for i in range(32)]
 depth=[x for x in r if x['kind']=='depth'];assert [(x['depth'],x['scope'],x['area'])for x in depth]==[(str(i),'complete',str(3937 if i==0 else 32 if i==1 else 0))for i in range(33)]
 assert {x['metric']:x['metric_value']for x in r if x['kind']=='summary'}=={'union_area':'32','overlap_area':'0','sum_area':'32','uncovered_box_area':'3937','max_depth':'1','float_endpoint_collision':'True','box_x0':str(O),'box_y0':str(O),'box_x1':str(O+63),'box_y1':str(O+63),'box_area':'3969'}
 assert all(x['scope']=='complete'for x in r if x['kind']in ('summary','rectangle','depth'))
 return len(r)*12
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from rect_csv import export
 data={'rectangles':[dict(id=f'r{i}',x0=str(O+2*i),y0=str(O+2*i),x1=str(O+2*i+1),y1=str(O+2*i+1))for i in range(32)]}
 raw=export(data);cells=verify(raw)
 for altered in [raw.replace('"complete","r0"','"known_subset","r0"',1),raw.replace('"3937"','"3936"')]:
  assert altered!=raw
  try:verify(altered)
  except AssertionError:pass
  else:raise AssertionError('alteration missed')
 r=rows(export({'rectangles':[dict(id='v',x0='0',y0='0',x1='1/2',y1='2'),dict(id='m',x0=None,y0='💡,\r\n"',x1=''),dict(id='z',x0='0',y0='0',x1='0',y1='1')]}))
 c={(x['id'],x['coordinate']):x for x in r if x['kind']=='coordinate'}
 assert [c['m',k]['state']for k in KEYS]==['null','invalid','blank','absent'];assert c['m','y0']['raw']=='json:'+json.dumps('💡,\r\n"',ensure_ascii=False);assert c['z','x0']['exact']=='0' and c['z','x0']['status']=='invalid_extent'
 assert all(x['scope']=='known_subset'for x in r if x['kind']in ('rectangle','summary','depth'));assert [x['area']for x in r if x['kind']=='rectangle']==['1']
 print(json.dumps(dict(rows=210,columns=12,field_positions=cells,exact_coordinates=128,rectangle_areas=32,depth_rows=33,altered_detected=2,typed_sparse=True,sha256=hashlib.sha256(raw.encode()).hexdigest(),scope='actual isolated Python, no Office or physical mapping'),sort_keys=True,indent=2))
if __name__=='__main__':main()
