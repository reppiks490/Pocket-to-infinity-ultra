"""Independent maximum synthetic abstract count coverage table positions."""
import csv,io,json,hashlib,copy
from count_csv import export
FIELDS=('kind','id','detail','present','raw','state','display','places','mode','minimum','maximum','possible_count_values','compatible','partition_minimum','partition_maximum','available')
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def max_input():
 ids=[str(i) for i in range(64)]
 return dict(denominator=64,declared_ids=ids,records=[dict(id=i,value=dict(display='2',places=0,mode='half_even')) for i in ids])
def expected():
 pairs=[('denominator',64),('declared',64),('observed',64),('unavailable',0),('impossible_labels',0),('complete',True),('observed_minimum_sum',64),('observed_maximum_sum',64),('complete_compatible',True),('scope','observed abstract categories only; no inferred missing or actual counts')]
 pairs += [('state_'+x,64 if x=='observed' else 0) for x in ['absent','null','blank','invalid','observed']]
 rows=[dict(kind='summary',id=k,detail=v) for k,v in pairs]
 for i in range(64):
  raw=dict(display='2',places=0,mode='half_even')
  rows.append(dict(kind='record',id=str(i),present=True,raw=raw,state='observed',available=True,**raw,minimum=1,maximum=1,possible_count_values=1,compatible=True,partition_minimum=1,partition_maximum=1))
 return [[canon(r.get(k)) for k in FIELDS] for r in rows]
def validate(rows):return rows[0]==list(FIELDS) and rows[1:]==expected()
def main():
 text=export(max_input());rows=list(csv.reader(io.StringIO(text,newline=''),strict=True));assert validate(rows)
 for i,j,v in [(6,2,'1'),(16,13,'0'),(16,5,canon('absent'))]:
  m=copy.deepcopy(rows);assert m[i][j]!=v;m[i][j]=v;assert not validate(m)
 assert text==export(max_input())
 print(json.dumps(dict(data_rows=len(rows)-1,columns=len(FIELDS),typed_positions=(len(rows)-1)*len(FIELDS),mismatches=0,mutations_rejected=3,csv_sha256=hashlib.sha256(text.encode()).hexdigest(),csv_bytes=len(text.encode()),scope='synthetic abstract fixture grid, not actual count recovery or Office'),sort_keys=True))
if __name__=='__main__':main()
