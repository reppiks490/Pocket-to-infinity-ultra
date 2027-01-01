"""Independent maximum synthetic typed rounded-total CSV position check."""
import csv,io,json,hashlib,copy
from total_csv import export
FIELDS=('kind','id','detail','present','raw','state','display','places','mode','quantum','lower','upper','lower_closed','upper_closed','available')
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)
def max_input():
 ids=[str(i) for i in range(64)]
 return dict(declared_ids=ids,records=[dict(id=i,value=dict(display='1' if int(i)%2==0 else '-1',places=0,mode='half_even')) for i in ids],total=dict(display='0',places=0,mode='half_even'))
def expected():
 rows=[]
 pairs=[('declared',64),('observed',64),('unavailable',0),('complete',True),('complete_compatible',True),('scope','observed independent abstract labels only; no imputation or inferred actual values')]
 pairs += [('state_'+x,64 if x=='observed' else 0) for x in ['absent','null','blank','invalid','observed']]
 for k,v in pairs:rows.append(dict(kind='summary',id=k,detail=v))
 rows.append(dict(kind='interval',id='observed_total',available=True,lower='-32',upper='32',lower_closed=False,upper_closed=False))
 rows.append(dict(kind='interval',id='reported_total',available=True,display='0',places=0,mode='half_even',quantum='1',lower='-1/2',upper='1/2',lower_closed=True,upper_closed=True))
 rows.append(dict(kind='interval',id='complete_intersection',available=True,lower='-1/2',upper='1/2',lower_closed=True,upper_closed=True))
 for i in range(64):
  d='1' if i%2==0 else '-1'
  raw=dict(display=d,places=0,mode='half_even')
  a,b=('1/2','3/2') if d=='1' else ('-3/2','-1/2')
  rows.append(dict(kind='record',id=str(i),present=True,raw=raw,state='observed',available=True,**raw,quantum='1',lower=a,upper=b,lower_closed=False,upper_closed=False))
 return [[canon(r.get(k)) for k in FIELDS] for r in rows]
def validate(rows):
 return rows[0]==list(FIELDS) and rows[1:]==expected()
def main():
 text=export(max_input());rows=list(csv.reader(io.StringIO(text,newline=''),strict=True))
 assert validate(rows)
 for i,j,v in [(4,2,'1'),(12,10,canon('-31')),(15,5,canon('absent'))]:
  m=copy.deepcopy(rows);assert m[i][j]!=v;m[i][j]=v;assert not validate(m)
 assert export(max_input())==text
 print(json.dumps(dict(data_rows=len(rows)-1,columns=len(FIELDS),typed_positions=(len(rows)-1)*len(FIELDS),mismatches=0,mutations_rejected=3,csv_sha256=hashlib.sha256(text.encode()).hexdigest(),csv_bytes=len(text.encode()),scope='independent fixture grid, not Office or installed host'),sort_keys=True))
if __name__=='__main__':main()
