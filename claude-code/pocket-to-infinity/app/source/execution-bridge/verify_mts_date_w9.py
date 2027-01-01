import json,pathlib,datetime
from pocket_executor import Executor
from treasury_mts_projection import project
e=Executor();assert len(e.routes)==756
a={'date':'2024-09-30','limit':5}
r=e.run('treasury.mts_table1_snapshot',a,'execute');assert r['status']=='EXECUTED',r
p=r['result']['records'];assert p['returned_count']==5 and p['record_date']==a['date']
today=datetime.datetime.now(datetime.timezone.utc).date()
cases=[{'date':today.isoformat(),'limit':1},{'date':(today+datetime.timedelta(days=2)).isoformat(),'limit':1},{'date':'2024-02-30','limit':1},{'date':'1980-10-30','limit':1}]
for b in cases:
 x=e.run('treasury.mts_table1_snapshot',b,'execute');assert x['status']=='REFUSED' and not x['attempted']
for b in [{'date':'2024-02-29','limit':1},{'date':(today-datetime.timedelta(days=1)).isoformat(),'limit':1}]:
 assert e.run('treasury.mts_table1_snapshot',b,'plan')['status']=='READY_TO_TEST'
rows=p['records'];bad={**rows[0],'classification_id':'１２'}
try:project(a,{'data':[bad],'meta':{'total-count':1}})
except ValueError:pass
else:raise AssertionError('not ASCII numeric id')
pathlib.Path('MTS_DATE_W9_PY.json').write_text(json.dumps({'arguments':a,'result':r['result'],'invalid':cases},indent=2))
print('756 routes; live exact Treasury observation; historical cutoff four refusals, two valid plans; ASCII identity fixture')
