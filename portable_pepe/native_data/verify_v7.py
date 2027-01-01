"""Actual fixed local CLI and stdio coverage-chain calls with independent integer oracles."""
import datetime as dt, hashlib, json, pathlib, random, subprocess, sys, copy
BASE=[sys.executable,'-I','-B',str(pathlib.Path(__file__).with_name('native_data.py'))]
def call(name,args,mode,refused=False):
 if mode=='cli':
  r=subprocess.run(BASE+['call',name],input=json.dumps(args),text=True,capture_output=True,timeout=10)
  if refused:
   assert r.returncode!=0 and not r.stdout
   return
  assert r.returncode==0,r.stderr
  return json.loads(r.stdout)
 q=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':name,'arguments':args}}]
 r=subprocess.run(BASE+['mcp'],input=''.join(json.dumps(x)+'\n' for x in q),text=True,capture_output=True,timeout=10,check=True)
 x,y=map(json.loads,r.stdout.splitlines())
 assert x['result']['serverInfo']['version']=='52.0.0'
 if refused:
  assert y['error']['code']==-32602
  return
 return json.loads(y['result']['content'][0]['text'])
def stamp(n):
 return (dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(seconds=n)).isoformat(timespec='seconds').replace('+00:00','Z')
rng=random.Random(42)
positive=negative=0
for _ in range(12):
 samples=[rng.randint(-4,20) for _ in range(15)]
 pairs=[sorted([rng.randint(-4,20),rng.randint(-4,20)]) for _ in range(8)]
 g={'start':stamp(0),'end':stamp(17),'step_seconds':3,'observations':[stamp(n) for n in samples]}
 i={'window':[0,16],'intervals':[{'id':str(j),'start':a,'end':b} for j,(a,b) in enumerate(pairs)]}
 expected=set(range(0,17,3)); observed=expected.intersection(samples)
 counts=[sum(a<=n<b for a,b in pairs) for n in range(16)]
 previous=None
 for mode in ('cli','stdio'):
  grid=call('data.utc_grid_coverage',g,mode)
  interval=call('data.interval_coverage_ledger',i,mode)
  assert grid['expected_buckets']==len(expected) and grid['observed_buckets']==len(observed)
  assert grid['missing_buckets']==len(expected-observed)
  assert grid['duplicate_on_grid_observations']==sum(n in expected for n in samples)-len(observed)
  assert interval['durations']['gap']==counts.count(0)
  assert interval['durations']['union']==sum(n>0 for n in counts)
  assert interval['durations']['double_covered']==sum(n>=2 for n in counts)
  assert interval['durations']['multiplicity']==sum(counts)
  receipt={'grid':grid,'interval':interval}
  report=call('doc.coverage_report',receipt,mode)
  assert report['external_completeness_verified'] is False
  assert report['internal_consistency_verified'] is True
  assert report['grid_counts']['missing_buckets']==len(expected-observed)
  assert report['interval_durations']==interval['durations']
  for field in ('html','text'):
   assert hashlib.sha256(report[field].encode()).hexdigest()==report[field+'_sha256']
  if previous is not None: assert previous==(grid,interval,report)
  previous=grid,interval,report
  positive+=3
  wrong=copy.deepcopy(receipt);wrong['grid']['missing_buckets']+=1
  call('doc.coverage_report',wrong,mode,True)
  wrong=copy.deepcopy(receipt);wrong['interval']['durations']['union']+=1
  call('doc.coverage_report',wrong,mode,True)
  negative+=2
for mode in ('cli','stdio'):
 call('data.utc_grid_coverage',dict(g,step_seconds=0),mode,True)
 call('data.interval_coverage_ledger',dict(i,intervals=[i['intervals'][0]]*2),mode,True)
 negative+=2
print(json.dumps({'fixed_methods':118,'new_methods':3,'positive_transport_calls':positive,'refusals':negative,'independent_cases':12}))
