"""Independently specified maximum paired CDF grid."""
import json,csv,io,hashlib
from cdf_csv import export
FIELDS='kind id point point_raw_json a_state b_state a_raw_json b_raw_json a b paired cdf_a cdf_b difference next_width area cdf_a_display cdf_b_display difference_display rounded_cdf_difference difference_error detail'.split()
def main():
 items=[dict(id='r'+str(i),point=str(i),a='1' if i==0 else '0',b='1' if i==63 else '0') for i in range(64)]
 data=export(dict(items=items,places=3,mode='half_up'));actual=list(csv.reader(io.StringIO(data,newline=''),strict=True));assert actual.pop(0)==FIELDS;actual=[[json.loads(z) for z in r] for r in actual]
 exp=[]
 def add(**kw):exp.append([kw.get(k) for k in FIELDS])
 def summary(k,v):add(kind='summary',id=k,detail=v)
 for k,v in [('declared',64),('paired',64),('unpaired',0),('complete',True),('observed_status','defined'),('complete_status','defined'),('scope','observed_paired_support_only'),('places',3),('mode','half_up')]:summary(k,v)
 for side in ('a','b'):
  for k in ('absent','null','blank','invalid','observed'):summary(side+'_'+k,64 if k=='observed' else 0)
 for k,v in [('count',64),('total_a','1'),('total_b','1'),('cdf_area','63'),('max_cdf_difference','1')]:summary('observed_'+k,v)
 for k,v in [('quantum','1/1000'),('area_display','63.000'),('rounded_cdf_area','63'),('area_error','0'),('area_error_bound','63/1000')]:summary(k,v)
 for x in items:add(kind='record',**x,point_raw_json=json.dumps(x['point']),a_state='observed',b_state='observed',a_raw_json=json.dumps(x['a']),b_raw_json=json.dumps(x['b']),paired=True)
 for i,x in enumerate(items):
  final=i==63
  add(kind='observed',point=x['point'],a=x['a'],b=x['b'],cdf_a='1',cdf_b='1' if final else '0',difference='0' if final else '1',next_width=None if final else '1',area=None if final else '1',cdf_a_display='1.000',cdf_b_display='1.000' if final else '0.000',difference_display='0.000' if final else '1.000',rounded_cdf_difference='0' if final else '1',difference_error='0')
 assert len(actual)==len(exp)==157
 assert all(type(a) is type(b) and a==b for r,s in zip(actual,exp) for a,b in zip(r,s))
 for i,j,v in [(29,8,None),(93,15,'0'),(22,21,'62')]:
  altered=[r[:] for r in actual];altered[i][j]=v;assert altered!=exp
 print(json.dumps(dict(rows=157,columns=22,positions=3454,mismatches=0,mutations_rejected=3,csv_sha256=hashlib.sha256(data.encode()).hexdigest(),scope='actual isolated, no spreadsheet application'),sort_keys=True))
if __name__=='__main__':main()
