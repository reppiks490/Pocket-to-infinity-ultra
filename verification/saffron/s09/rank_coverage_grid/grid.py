"""Independent maximum pair-order CSV reconciliation."""
import csv,io,json,hashlib
from pathlib import Path
PINS={'rank_compare.py':'f495363473b360717db55c954272e1283f92715b3eb97d62cf8406f14f081c62','rank_sparse.py':'9573fa5ed94ad245d4d12195cfeb10b24342a2910341712823a3c0bc37afec65','rank_csv.py':'f8fcf826c39e3d7cbd264b61b7668a37120f7de4f4bfd7734a0df4e4efba6051'}
O=10**18;K='concordant discordant left_tie right_tie both_tie'.split()
def parse(raw):
 r=csv.DictReader(io.StringIO(raw,newline=''));assert r.fieldnames=='kind scope id left_state left_raw left_exact right_state right_raw right_exact concordant discordant left_tie right_tie both_tie metric value'.split();a=list(r);assert all(len(x)==16 and None not in x.values()for x in a);return a
def verify(raw):
 r=parse(raw);assert len(r)==79
 assert {x['metric']:x['value']for x in r if x['kind']=='coverage'}=={'declared_items':'64','left_observed':'64','right_observed':'64','paired_items':'64','declared_pairs':'2016','known_pairs':'2016','pair_coverage':'1'}
 rows=[x for x in r if x['kind']=='item'];assert len(rows)==64
 for i,x in enumerate(rows):
  for side,v in [('left',O+i),('right',-i)]:assert (x['id'],x['scope'],x[side+'_state'],x[side+'_raw'],x[side+'_exact'])==(str(i),'complete','observed','json:'+json.dumps(str(v)),str(v))
  assert [x[k]for k in K]==['0','63','0','0','0']
 q=[x for x in r if x['kind']=='counts'];assert len(q)==1 and [q[0][k]for k in K]==['0','2016','0','0','0'];assert q[0]['scope']=='complete'
 assert {x['metric']:x['value']for x in r if x['kind']=='metric'}=={'pairs':'2016','tau_a':'-1','gamma':'-1','tau_b_sign':'-1','tau_b_squared':'1','float_pair_disagreements':'2016'}
 return len(r)*16
def main():
 for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
 from rank_csv import export
 raw=export({'items':[dict(id=str(i),left=str(O+i),right=str(-i))for i in range(64)]});cells=verify(raw)
 for bad in (raw.replace('"complete","0"','"known_subset","0"',1),raw.replace('"0","63","0","0","0"','"1","62","0","0","0"',1)):
  assert bad!=raw
  try:verify(bad)
  except AssertionError:pass
  else:raise AssertionError('alteration missed')
 r=parse(export({'items':[dict(id='a',left='-0',right='1'),dict(id='b',left='1',right='0'),dict(id='c',left=None,right='💡,\r\n"'),dict(id='d',right=False)]}));q=[x for x in r if x['kind']=='item'];assert [x['scope']for x in q]==['known_subset','known_subset','unavailable','unavailable'];assert q[0]['left_raw']=='json:"-0"' and q[0]['left_exact']=='0' and q[2]['left_raw']=='json:null' and q[2]['right_raw']=='json:'+json.dumps('💡,\r\n"',ensure_ascii=False) and q[3]['left_state']=='absent' and q[3]['right_raw']=='json:false'
 assert q[0]['discordant']==q[1]['discordant']=='1' and q[2]['discordant']==q[3]['discordant']==''
 assert next(x['value']for x in r if x['metric']=='pair_coverage')=='1/6'
 print(json.dumps(dict(data_rows=79,columns=16,field_positions=cells,source_items=64,pairs=2016,per_item_counts=320,alterations_detected=2,typed_sparse=True,sha256=hashlib.sha256(raw.encode()).hexdigest(),scope='Actual isolated Python; no spreadsheet or human ranking'),sort_keys=True,indent=2))
if __name__=='__main__':main()
