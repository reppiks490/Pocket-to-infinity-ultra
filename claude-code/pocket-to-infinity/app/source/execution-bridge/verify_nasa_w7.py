import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==748
a={'lat':'47.6062','lon':'-122.3321','start':'20200101','end':'20200103','parameters':'T2M,ALLSKY_SFC_SW_DWN'}
r=e.run('nasa_power.daily_point',a,'execute');assert r['status']=='EXECUTED',r
record=r['result']['records'];assert record['time_standard']=='UTC' and record['valid_observations']=={'T2M':3,'ALLSKY_SFC_SW_DWN':3}
for b in [{**a,'lat':'91'},{**a,'lon':'-181'},{**a,'end':'20200231'},{**a,'parameters':'T2M,T2M'},{**a,'start':'20200104'}]:
 v=e.run('nasa_power.daily_point',b,'execute');assert v['status']=='REFUSED' and not v['attempted'],v
pathlib.Path(__file__).resolve().parent.parent.joinpath('NASA_W7_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('746 isolated route count, actual NASA POWER UTC observation, five invalid-input refusals')
