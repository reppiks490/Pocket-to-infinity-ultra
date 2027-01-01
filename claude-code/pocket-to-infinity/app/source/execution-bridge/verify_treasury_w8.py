from pocket_executor import Executor
import json,pathlib
e=Executor();assert len(e.routes)==749
a={'date':'2024-09-30','limit':5}
r=e.run('treasury.mts_table1_snapshot',a,'execute');assert r['status']=='EXECUTED',r
p=r['result']['records'];assert p['record_date']==a['date'] and p['returned_count']==5 and p['total_count']>=5 and p['complete']==(p['total_count']==5)
assert all(isinstance(x['current_month_gross_rcpt_amt'],str) for x in p['records'])
for b in [{**a,'date':'2024-02-30'},{**a,'limit':0},{**a,'date':'2030-01-01'},{**a,'extra':1}]:
 v=e.run('treasury.mts_table1_snapshot',b,'execute');assert v['status']=='REFUSED' and not v['attempted'],v
pathlib.Path(__file__).resolve().parent.parent.joinpath('TREASURY_W8_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('749 registered; actual exact Treasury historical metadata; four refused inputs')
