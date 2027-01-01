import itertools,json,math,datetime as dt,pathlib,statistics
from pocket_executor import Executor
e=Executor();assert len(e.routes)==909
samples=json.loads(pathlib.Path('galaxy/examples.json').read_text());cases=[]
keys=['astro.sun_path','astro.solar_events','astro.moon_phase','astro.dark_windows','terrain.least_cost_path','geometry.simplify_trace','geometry.interior_label','stats.natural_breaks']
def ck(k,a,status='EXECUTED'):
 r=e.run(k,a,'execute');assert r['status']==status,(k,a,r)
 if status=='EXECUTED':
  q=r['result']
  if k=='astro.sun_path':
   assert len(q['samples'])==24 and all(-90<=s['altitude_deg']<=90 and 0<=s['bearing_deg']<360 for s in q['samples'])
   assert all((dt.datetime.fromisoformat(y['utc'])-dt.datetime.fromisoformat(x['utc'])).total_seconds()==3600 for x,y in zip(q['samples'],q['samples'][1:]))
  elif k=='astro.solar_events':
   for x,y in [('sunrise','sunset'),('dawn','dusk'),('nautical_dawn','nautical_dusk'),('astronomical_dawn','astronomical_dusk')]:
    assert (q[x] is None)==(q[y] is None)
    if q[x]:assert q[x]<q['solar_noon']<q[y]
  elif k=='astro.moon_phase':assert 0<=q['illuminated_fraction']<=1 and 0<=q['phase']<=1 and 350000<q['distance_km']<410000
  elif k=='astro.dark_windows':
   assert q['resolution_minutes']==10 and q['total_minutes']==sum(w['minutes'] for w in q['windows'])
   assert all((dt.datetime.fromisoformat(w['end'])-dt.datetime.fromisoformat(w['start'])).total_seconds()==60*w['minutes'] and w['minutes']%10==0 for w in q['windows'])
  elif k=='terrain.least_cost_path':
   if q['reachable']:
    assert q['path'][0]==a['start'] and q['path'][-1]==a['end']
    assert q['cost']==sum(a['costs'][i][j] for i,j in q['path'][1:])
    assert all(abs(i-x)+abs(j-y)==1 for (i,j),(x,y) in zip(q['path'],q['path'][1:]))
   else:assert q=={'reachable':False,'cost':None,'path':[]}
  elif k=='geometry.simplify_trace':
   assert q['points']==[a['points'][i] for i in q['indices']] and q['indices'][0]==0 and q['indices'][-1]==len(a['points'])-1
  elif k=='geometry.interior_label':
   assert q['clearance']>0
   x,y=q['point'];ring=a['ring']
   inside=False
   for (u,v),(p,w) in zip(ring,ring[1:]+ring[:1]):
    if (v>y)!=(w>y) and x<(p-u)*(y-v)/(w-v)+u:inside=not inside
   assert inside
  else:
   values=sorted(a['values']);n=len(values);c=a['classes'];assert list(itertools.chain.from_iterable(q['groups']))==values and len(q['groups'])==c
   if n<=12:
    def sse(g):return sum((x-statistics.mean(g))**2 for x in g)
    best=min(sum(sse(values[i:j]) for i,j in zip((0,*split),(*split,n))) for split in itertools.combinations(range(1,n),c-1))
    assert math.isclose(q['sse'],best,abs_tol=1e-5),q
 else:assert not r['attempted'] or r['status']=='REFUSED'
 cases.append({'route':k,'arguments':a,'status':status,'attempted':r['attempted'],'result':r.get('result')})
 return r.get('result')
for k in keys:ck(k,samples[k])
# Distinct independent boundary controls.
q=ck('astro.solar_events',{'date':'2024-03-20','lat':0,'lon':0});hours=(dt.datetime.fromisoformat(q['sunset'])-dt.datetime.fromisoformat(q['sunrise'])).total_seconds()/3600;assert 11.8<hours<12.3
q=ck('astro.solar_events',{'date':'2024-06-21','lat':78,'lon':15});assert q['sunrise'] is None and q['unreached']['sunrise']=='above'
q=ck('astro.moon_phase',{'utc':'2026-08-12T18:00:00Z'});assert q['illuminated_fraction']<.01
ck('astro.sun_path',{'date':'2024-12-21','lat':-41,'lon':174.5})
ck('astro.dark_windows',{'date':'2024-06-21','lat':78,'lon':15})
q=ck('terrain.least_cost_path',{'costs':[[1,0],[0,1]],'start':[0,0],'end':[1,1]});assert not q['reachable']
q=ck('terrain.least_cost_path',{'costs':[[1,5],[1,1]],'start':[0,0],'end':[1,1]});assert q['cost']==2
q=ck('geometry.simplify_trace',{'points':[[0,0],[1,0],[2,0],[3,0]],'tolerance':0});assert q['indices']==[0,3]
q=ck('geometry.interior_label',{'ring':[[0,0],[10,0],[10,10],[0,10]],'precision':.1});assert math.dist(q['point'],[5,5])<=.15 and abs(q['clearance']-5)<=.1
ck('stats.natural_breaks',{'values':[999990,999991,999995,999996,1000000],'classes':2})
for k,a in [('astro.sun_path',{'date':'2024-02-30','lat':0,'lon':0}),('astro.solar_events',{'date':'2024-01-01','lat':91,'lon':0}),('astro.moon_phase',{'utc':'2024-02-30T00:00:00Z'}),('astro.dark_windows',{'date':'2024-01-01','lat':0,'lon':181}),('terrain.least_cost_path',{'costs':[[1],[1,2]],'start':[0,0],'end':[1,0]}),('geometry.simplify_trace',{'points':[[0,0]],'tolerance':1}),('geometry.interior_label',{'ring':[[0,0],[10,10],[0,10],[10,0]],'precision':.1}),('stats.natural_breaks',{'values':[1,1,1],'classes':2})]:ck(k,a,'REFUSED')
for k in keys:ck(k,{**samples[k],'url':'https://example.com'},'REFUSED')
pathlib.Path('C_FIELD_W52_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),'cases; 18 actual positive operations, 16 input refusals, independent invariants and brute-force class splits')
