"""Maximum synthetic allocation grid, signed zero and sparse identity readback."""
import csv,io,json,hashlib
from pathlib import Path
from fractions import Fraction as F
P=Path(__file__).resolve().parent
pins={'allocation_csv.py':'7f330a6d9f55d86fcadd44fd74b9169b1182eaf8a07ea25b681328a9c1ec6b5b','allocation_observation.py':'18c1627861f9c74764b8d6952c026886a913f4b82e2b92aaf4415b0f02513d74','capped_allocate.py':'daae3dcd71f6332344c65cb7593d4fabbf8056822310ad14b85bd826b6bcae42'}
for f,h in pins.items():assert hashlib.sha256((P/f).read_bytes()).hexdigest()==h
from allocation_csv import export,verify
rows=[];obs=[];truth={}
for i in range(500):
 k=f'R{i:03}';rows.append(dict(id=k,weight=i+1,minimum=i%2,maximum=10))
 kind=i%10
 if kind==0:truth[k]=('absent','absent','');continue
 if kind==1:obs.append(dict(id=k));truth[k]=('missing','missing','');continue
 v=[None,' ',0,10,False,-0.0,'雪,e\u0301🙂\r\n\"x\"',11][kind-2]
 obs.append(dict(id=k,delivered=v))
 typ={type(None):'null',str:'text',int:'integer',bool:'boolean',float:'number'}[type(v)]
 state=['null','blank','observed','observed','invalid','invalid','invalid','invalid'][kind-2]
 truth[k]=(state,typ,'json:'+json.dumps(v,ensure_ascii=True,separators=(',',':')))
a=dict(plan=dict(total=2500,rows=rows),observations=obs)
s=export(a);data=list(csv.DictReader(io.StringIO(s,newline='')));items=[r for r in data if r['kind']=='item'];assert len(items)==500 and len(data[0])==15
allocated=sum(int(x['allocated']) for x in items);assert allocated==2500
assert sum(F(x['ideal_exact']) for x in items)==2500
observed=known=known_plan=short=surplus=0;states={}
for x in items:
 k=x['id'];i=int(k[1:]);assert (x['state'],x['delivered_type'],x['delivered_json'])==truth[k]
 assert x['weight']==str(i+1) and x['minimum']==str(i%2) and x['maximum']=='10'
 target=int(x['allocated']);assert i%2<=target<=10
 states[x['state']]=states.get(x['state'],0)+1
 if x['state']=='observed':
  v=json.loads(x['delivered_json'][5:]);observed+=1;known+=v;known_plan+=target
  short+=max(0,target-v);surplus+=max(0,v-target)
  assert x['observed_delivered']==str(v) and x['shortfall']==str(max(0,target-v)) and x['surplus']==str(max(0,v-target))
 else:assert x['observed_delivered']==x['shortfall']==x['surplus']==''
summary={r['id']:json.loads(r['detail_value'][5:]) for r in data if r['kind']=='summary'}
for k,v in [('observed_count',observed),('known_delivered',known),('observed_plan_units',known_plan),('unobserved_plan_units',2500-known_plan),('known_shortfall',short),('known_surplus',surplus),('shortfall_min',short),('shortfall_max',short+2500-known_plan)]:assert summary[k]==v
assert 'json:-0.0' in s
a['plan']['rows'].reverse();a['observations'].reverse();assert export(a)==s
assert not verify(a,s.replace('json:-0.0','json:0.0',1)) and not verify(a,s.replace('\r\n','\n'))
print(json.dumps(dict(pins=pins,data_rows=len(data),columns=15,cell_count=len(data)*15,item_rows=500,states=states,allocated_total=allocated,summary=summary,bytes=len(s.encode()),sha256=hashlib.sha256(s.encode()).hexdigest(),reverse_exact=True,signed_zero_distinct=True,changed_byte_controls=2),indent=2,sort_keys=True))
