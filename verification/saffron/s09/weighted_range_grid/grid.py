"""Independent maximum abstract weighted-range typed positions."""
import csv,io,json,hashlib,copy
from weighted_csv import export
FIELDS=('kind','id','detail','present','raw','state','value_low','value_high','weight_low','weight_high','minimum','maximum','zero_total_possible','positive_total_possible','outward_minimum','outward_maximum','certified_display','available')
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def box():return dict(value_low='0',value_high='1',weight_low='0',weight_high='1')
def max_input():
 ids=[str(i) for i in range(64)]
 return dict(declared_ids=ids,records=[dict(id=i,value=box()) for i in ids],places=2,mode='half_even')
def expected():
 pairs=[('declared',64),('observed',64),('unavailable',0),('complete',True),('complete_status','defined'),('scope','observed independent abstract boxes only; no imputation or actual mean inference')]
 pairs += [('state_'+x,64 if x=='observed' else 0) for x in ['absent','null','blank','invalid','observed']]
 pairs += [('places',2),('mode','half_even'),('display_status','ambiguous')]
 rows=[dict(kind='summary',id=k,detail=v) for k,v in pairs]
 for k in ('observed_range','complete_range'):
  rows.append(dict(kind='range',id=k,available=True,weight_low='0',weight_high='64',minimum='0',maximum='1',zero_total_possible=True,positive_total_possible=True,outward_minimum='0.00',outward_maximum='1.00',certified_display=None))
 for i in range(64):rows.append(dict(kind='record',id=str(i),present=True,raw=box(),state='observed',available=True,**box()))
 return [[canon(r.get(k)) for k in FIELDS] for r in rows]
def validate(rows):return rows[0]==list(FIELDS) and rows[1:]==expected()
def main():
 text=export(max_input());rows=list(csv.reader(io.StringIO(text,newline=''),strict=True));assert validate(rows)
 for i,j,v in [(4,2,'1'),(15,11,canon('2')),(17,5,canon('absent'))]:
  m=copy.deepcopy(rows);assert m[i][j]!=v;m[i][j]=v;assert not validate(m)
 assert export(max_input())==text
 print(json.dumps(dict(data_rows=len(rows)-1,columns=len(FIELDS),typed_positions=(len(rows)-1)*len(FIELDS),mismatches=0,mutations_rejected=3,csv_sha256=hashlib.sha256(text.encode()).hexdigest(),csv_bytes=len(text.encode()),scope='independent synthetic abstract typed grid, no actual mean inference or Office'),sort_keys=True))
if __name__=='__main__':main()
