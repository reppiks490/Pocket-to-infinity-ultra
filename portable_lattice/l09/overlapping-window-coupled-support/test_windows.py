import collections,copy,hashlib,itertools,json,pathlib,random,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent;CLI=HERE/'windows.py';C=HERE.parent/'coupled-capacity/coupled_capacity.py';A=HERE.parent/'capacity-envelope/envelope.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def proc(path,v):return subprocess.run([sys.executable,'-I','-B',str(path)],input=v if type(v) is bytes else canon(v),capture_output=True,timeout=180)
def actual(path,v):
 r=proc(path,v);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout)
def wrap(q,windows):return dict(coupled_request=q,coupled_receipt_sha256=sha(actual(C,q)),windows=windows)
def make(r,choices,rules,windows):
 units=dict(duration='tick',demand='units');q=dict(units=units,request=r,binding_sha256=sha(dict(units=units,request=r)),receipt_sha256=sha(actual(A,r)),choices=choices,rules=rules);return wrap(q,windows)
def w(l,r,lo=1,hi=4294967295,dlo='0',dhi='9999999999999999999999999999999999999999'):
 return dict(start=l,end=r,overload_min=lo,overload_max=hi,deficit_min=dlo,deficit_max=dhi)
def model(overlap=False):
 r=dict(window=[0,4],intervals=[dict(id='load',start=0,end=4,weight=1)],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=2) for i in range(4)])
 choices=[dict(schedule_ordinal=i,values=[0,2]) for i in range(4)];rules=[dict(kind='budget',ordinals=list(range(4)),min_unit_time='6',max_unit_time='6')]
 return make(r,choices,rules,[w(0,2),w(1,3) if overlap else w(2,4)])
def oracle(x):
 q=x['coupled_request'];r=q['request'];ss=r['schedule'];ws=x['windows'];choices={z['schedule_ordinal']:z['values'] for z in q['choices']}
 ticks=[]
 for t in range(*r['window']):
  load=sum(z['weight'] for z in r['intervals'] if z['start']<=t<z['end']);idx=next((i for i,s in enumerate(ss) if s['start']<=t<s['end']),None)
  mask=sum(1<<i for i,z in enumerate(ws) if z['start']<=t<z['end']);ticks.append((t,load,idx,mask))
 geometry=collections.defaultdict(lambda:[0,0,0,0])
 for _,load,idx,mask in ticks:
  g=geometry[mask];offset=0 if idx is not None else 2;g[offset]+=1;g[offset+1]+=load
 pattern=collections.Counter();vectors=[[] for _ in ws]
 for cap in itertools.product(*[choices.get(i,[s['min_capacity']]) for i,s in enumerate(ss)]):
  if not all((len({cap[i] for i in z['ordinals']})==1 if z['kind']=='equal' else int(z['min_unit_time'])<=sum(cap[i]*(ss[i]['end']-ss[i]['start']) for i in z['ordinals'])<=int(z['max_unit_time'])) for z in q['rules']):continue
  states=[]
  for i,z in enumerate(ws):
   sub=[(load,idx) for t,load,idx,_ in ticks if z['start']<=t<z['end']]
   if any(idx is None for _,idx in sub):states.append('withheld');continue
   v=(sum(load>cap[idx] for load,idx in sub),sum(max(0,load-cap[idx]) for load,idx in sub));vectors[i].append(v)
   states.append('pass' if z['overload_min']<=v[0]<=z['overload_max'] and int(z['deficit_min'])<=v[1]<=int(z['deficit_max']) else 'fail')
  pattern[tuple(states)]+=1
 return geometry,pattern,vectors
def check(x):
 y=actual(CLI,x);g,p,v=oracle(x)
 assert {(z['mask']):[z['known_duration'],int(z['known_demand_unit_time']),z['unknown_duration'],int(z['unknown_demand_unit_time'])] for z in y['membership_geometry']}==dict(g)
 assert {tuple(z['states']):z['combination_count'] for z in y['patterns']}==dict(p)
 assert y['feasible_combination_count']==sum(p.values())
 for i,z in enumerate(y['windows']):
  if v[i]:
   assert z['bounds']=={'overload_duration':{'min':min(a for a,b in v[i]),'max':max(a for a,b in v[i])},'deficit_unit_time':{'min':str(min(b for a,b in v[i])),'max':str(max(b for a,b in v[i]))}}
   assert z['pass_count']==sum(n for states,n in p.items() if states[i]=='pass')
   assert z['fail_count']==sum(n for states,n in p.items() if states[i]=='fail')
  else:assert z['bounds'] is None and z['pass_count'] is None and z['fail_count'] is None
 return y
class Tests(unittest.TestCase):
 def test_same_margins_different_joint(self):
  a=check(model());b=check(model(True));self.assertEqual([z['pass_count'] for z in a['windows']],[2,2]);self.assertEqual([z['pass_count'] for z in b['windows']],[2,2]);self.assertEqual((a['all_windows_pass_count'],b['all_windows_pass_count']),(0,1));self.assertEqual((a['joint_status'],b['joint_status']),('never','possible'))
 def test_unknown_distinct_from_infeasible(self):
  r=dict(window=[0,5],intervals=[dict(id='load',start=0,end=5,weight=2)],schedule=[dict(start=0,end=2,min_capacity=0,max_capacity=2),dict(start=3,end=5,min_capacity=2,max_capacity=2)])
  x=make(r,[dict(schedule_ordinal=0,values=[0,2])],[],[w(0,2),w(1,4)]);a=check(x);self.assertEqual(a['joint_status'],'withheld');self.assertIsNone(a['all_windows_pass_count']);self.assertEqual(a['windows'][1]['unknown_duration'],1)
  q=x['coupled_request'];q['rules']=[dict(kind='budget',ordinals=[0],min_unit_time='1',max_unit_time='1')];b=check(wrap(q,x['windows']));self.assertEqual(b['joint_status'],'infeasible');self.assertEqual(b['patterns'],[])
 def test_exact_threshold_and_partial(self):
  r=dict(window=[0,6],intervals=[dict(id='x',start=0,end=6,weight=3)],schedule=[dict(start=0,end=2,min_capacity=0,max_capacity=2),dict(start=2,end=6,min_capacity=3,max_capacity=3)])
  x=make(r,[dict(schedule_ordinal=0,values=[0,2])],[],[w(1,4,1,1,'3','3'),w(2,6,0,0,'0','0')]);a=check(x);self.assertEqual([z['pass_count'] for z in a['windows']],[1,2]);self.assertEqual(a['all_windows_pass_count'],1)
 def test_exact_64_and_huge_integer(self):
  r=dict(window=[0,6],intervals=[dict(id='x',start=0,end=6,weight=1)],schedule=[dict(start=i,end=i+1,min_capacity=0,max_capacity=1) for i in range(6)])
  a=check(make(r,[dict(schedule_ordinal=i,values=[0,1]) for i in range(6)],[],[w(i,6) for i in range(6)]));self.assertEqual(a['feasible_combination_count'],64)
  l,h=-2147483648,2147483647;mass=(h-l)*(2**31-1);r=dict(window=[l,h],intervals=[dict(id='huge',start=l,end=h,weight=2**31-1)],schedule=[dict(start=l,end=h,min_capacity=0,max_capacity=0)])
  a=actual(CLI,make(r,[],[],[w(l,h,h-l,h-l,str(mass),str(mass))]));self.assertEqual(a['windows'][0]['bounds']['deficit_unit_time']['max'],str(mass));self.assertEqual(a['all_windows_pass_count'],1)
 def test_refusals(self):
  x=model(True)
  for mutate in (lambda y:y.update(coupled_receipt_sha256='0'*64),lambda y:y.update(windows=[]),lambda y:y.update(windows=[w(0,2)]*7),lambda y:y['windows'][0].update(start=-1),lambda y:y['windows'][0].update(end=0),lambda y:y['windows'][0].update(deficit_min='01'),lambda y:y['windows'][0].update(overload_min=True)):
   y=copy.deepcopy(x);mutate(y);r=proc(CLI,y);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for raw in (b'{"x":1,"x":2}',b'\xff',b'{"x":-0}',b' '*528385):r=proc(CLI,raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_seeded_dense_oracle(self):
  rng=random.Random(90041)
  for k in range(12):
   r=dict(window=[0,8],intervals=[dict(id=str(i),start=i,end=i+2,weight=rng.randrange(4)) for i in range(6)],schedule=[dict(start=2*i,end=2*i+2,min_capacity=0,max_capacity=4) for i in range(3)])
   choices=[dict(schedule_ordinal=i,values=sorted(rng.sample(range(5),2))) for i in range(3)]
   v=rng.randrange(20);rules=[dict(kind='budget',ordinals=[0,1,2],min_unit_time=str(v),max_unit_time=str(v+4))]
   check(make(r,choices,rules,[w(0,3,0,3,'0','5'),w(2,6,1,3,'1','8'),w(5,8),w(0,3,0,3,'0','5')]))
 def test_all_literal_sources(self):
  import tempfile,shutil
  q=model(True);relatives=['coupled-capacity/coupled_capacity.py','capacity-envelope/envelope.py','interval_ledger.py']
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td)/'portable_lattice/l09';cli=root/HERE.name/CLI.name;cli.parent.mkdir(parents=True);shutil.copyfile(CLI,cli)
   for rel in relatives:
    p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(HERE.parent/rel,p)
   (root/'unrelated.py').write_text('# inert unrelated source\n')
   self.assertEqual(proc(cli,q).stdout,proc(CLI,q).stdout)
   for rel in relatives:
    p=root/rel;b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);r=proc(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
    p.unlink();r=proc(cli,q);self.assertEqual((r.returncode,r.stdout),(2,b''));p.write_bytes(b)
 def test_all_unknown_and_known_zero(self):
  r=dict(window=[0,4],intervals=[dict(id='x',start=0,end=4,weight=0)],schedule=[])
  a=check(make(r,[],[],[w(0,4,0,0,'0','0')]));self.assertEqual(a['feasible_combination_count'],1);self.assertEqual(a['joint_status'],'withheld')
  r['schedule']=[dict(start=0,end=4,min_capacity=0,max_capacity=0)]
  a=check(make(r,[],[],[w(0,4,0,0,'0','0')]));self.assertEqual(a['joint_status'],'guaranteed');self.assertEqual(a['all_windows_pass_count'],1)
if __name__=='__main__':unittest.main()
