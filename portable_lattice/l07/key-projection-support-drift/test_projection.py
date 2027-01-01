import collections,copy,hashlib,itertools,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'projection.py'
B='portable_lattice.l07.impact.impact_audit';L01=ROOT/'portable_lattice/l01/schema_drift.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def invoke(cmd,q,cwd=ROOT):return subprocess.run(cmd,input=q if isinstance(q,bytes) else cj(q),cwd=cwd,capture_output=True,timeout=180)
def call(p,q):return invoke([sys.executable,'-I','-B',str(p)],q)
def fixture(n):return json.loads((P/f'example-{n}.json').read_bytes())
def typ(v):return (type(v).__name__,v.hex() if type(v) is float else v)
def bind(q):
 br=invoke([sys.executable,'-s','-B','-m',B],q);assert br.returncode==0 and not br.stderr
 pk=q['parent_keys'];pr={s:[{f'pos{i}':r[k] for i,k in enumerate(pk) if k in r} for r in q['parents_'+s]] for s in ('before','after')}
 sc=call(L01,pr);assert sc.returncode==0 and not sc.stderr
 return dict(impact_request=q,impact_stdout_sha256=hashlib.sha256(br.stdout).hexdigest(),parent_key_schema_stdout_sha256=hashlib.sha256(sc.stdout).hexdigest())
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''),r.stderr);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_KEY_PROJECTION_SUPPORT"}\n'))
 def test_stable_orphan_changed_reason(self):
  r=self.good(fixture('combination'));self.assertEqual(r['before']['diagnosis']['orphan_combination_only'],1);self.assertEqual(r['after']['diagnosis']['orphan_component_unsupported'],1)
  self.assertEqual(r['before']['minimum_size_histogram'],{'2':1});self.assertEqual(r['after']['minimum_size_histogram'],{'1':1})
  self.assertEqual(r['diagnostic_transition']['orphan_combination_only']['orphan_component_unsupported'],1)
  self.assertTrue(all(not f['types_added'] and not f['types_removed'] and f['absent_rate_change']=='unchanged' and f['null_rate_change']=='unchanged' for f in r['parent_key_schema']['fields']))
 def test_partial_cannot_lend(self):
  r=self.good(fixture('partial'));self.assertEqual(r['before']['complete_parent_rows'],1);self.assertEqual(r['before']['minimal_unsupported_mask_histogram'],{'1':1,'2':1})
  self.assertEqual(r['after']['diagnosis']['valid'],1);self.assertEqual(r['after']['diagnosis']['ambiguous'],1);self.assertEqual(r['after']['diagnosis']['absent'],1);self.assertEqual(r['after']['diagnosis']['null'],1)
 def test_typed_no_coercion(self):
  r=self.good(fixture('typed'));self.assertEqual(r['before']['diagnosis']['orphan_combination_only'],2);self.assertEqual(r['after']['diagnosis']['valid'],2);self.assertEqual(r['after']['diagnosis']['orphan_component_unsupported'],1)
 def test_empty_domain(self):
  r=self.good(fixture('empty'))
  for s in ('before','after'):
   self.assertEqual(r[s]['diagnosis']['orphan_no_complete_parent'],1);self.assertEqual(r[s]['minimum_size_histogram'],{});self.assertEqual(r[s]['minimal_unsupported_mask_histogram'],{})
  self.assertFalse(r['parent_key_schema']['comparison_available'])
 def test_many_minimal(self):
  r=self.good(fixture('many-minimal'));self.assertEqual(r['before']['minimal_unsupported_mask_histogram'],{'3':1,'5':1,'6':1});self.assertEqual(r['before']['minimum_size_histogram'],{'2':1});self.assertEqual(r['after']['diagnosis']['valid'],1)
 def test_independent_subset_oracle(self):
  for name in ('combination','partial','typed','empty','many-minimal'):
   q=fixture(name);r=self.good(q);v=q['impact_request'];pk=v['parent_keys'];ck=v['child_keys']
   for s in ('before','after'):
    parents=[tuple(typ(p[k]) for k in pk) for p in v['parents_'+s] if all(k in p and p[k] is not None for k in pk)]
    hist=collections.Counter();mins=collections.Counter()
    for c in v['children']:
     if not all(k in c and c[k] is not None for k in ck) or not parents:continue
     key=tuple(typ(c[k]) for k in ck)
     if key in parents:continue
     unsupported=[]
     for n in range(1,len(pk)+1):
      for subset in itertools.combinations(range(len(pk)),n):
       if not any(all(p[i]==key[i] for i in subset) for p in parents) and not any(set(z)<set(subset) for z in unsupported):unsupported.append(subset)
     mins[str(min(map(len,unsupported)))]+=1
     for z in unsupported:hist[str(sum(1<<i for i in z))]+=1
    self.assertEqual(r[s]['minimal_unsupported_mask_histogram'],dict(hist));self.assertEqual(r[s]['minimum_size_histogram'],dict(mins))
 def test_bound_256_arity8(self):
  pk=[f'p{i}' for i in range(8)];ck=[f'c{i}' for i in range(8)]
  p=[dict(zip(pk,[i]*8)) for i in range(256)];c=[dict(zip(ck,[i]*7+[i+1])) for i in range(256)]
  q=dict(parents_before=p,parents_after=p,children=c,parent_keys=pk,child_keys=ck);r=self.good(bind(q));self.assertEqual(sum(r['before']['diagnosis'].values()),256);self.assertEqual(r['before']['orphan_count'],256)
 def test_never_observed_position_and_no_raw_names(self):
  q=dict(parents_before=[{'private_alpha':'secret_literal'}],parents_after=[{'private_alpha':'secret_literal'}],children=[{'private_child_a':'secret_literal','private_child_b':2}],parent_keys=['private_alpha','private_beta'],child_keys=['private_child_a','private_child_b'])
  r=self.good(bind(q));self.assertEqual(r['positions_never_observed'],[1]);self.assertEqual(r['before']['diagnosis']['orphan_no_complete_parent'],1)
  raw=cj(r)
  for x in (b'private_alpha',b'private_beta',b'private_child_a',b'secret_literal'):self.assertNotIn(x,raw)
 def test_refusals(self):
  q=fixture('combination');q['impact_stdout_sha256']='0'*64;self.bad(q)
  q=fixture('combination');q['parent_key_schema_stdout_sha256']='0'*64;self.bad(q)
  q=fixture('combination');q['impact_request']['children']*=257;self.bad(q)
  self.bad(b'{"impact_request":{},"impact_request":{}}');self.bad(b'\xff');self.bad(b' '*1060000)
 def test_dependency(self):
  q=fixture('combination')
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);cli=root/CLI.relative_to(ROOT);cli.parent.mkdir(parents=True);cli.write_bytes(CLI.read_bytes());pins=json.loads((P/'SOURCE_PINS.json').read_bytes());self.assertEqual(len(pins),3)
   for x in pins:
    a=root/x['path'];a.parent.mkdir(parents=True,exist_ok=True);a.write_bytes((ROOT/x['path']).read_bytes())
   self.assertEqual(call(cli,q).returncode,0)
   for x in pins:
    a=root/x['path'];b=a.read_bytes();mark=b'# inert local marker\n';a.write_bytes(mark+b' '*(len(b)-len(mark)));r=call(cli,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));a.write_bytes(b)
if __name__=='__main__':unittest.main()
