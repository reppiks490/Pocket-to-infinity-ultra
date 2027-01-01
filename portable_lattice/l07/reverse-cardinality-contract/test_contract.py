import collections,copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'reverse_contract.py'
B='portable_lattice.l07.impact.impact_audit'
def cj(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def invoke(cmd,q,cwd=ROOT):return subprocess.run(cmd,input=q if isinstance(q,bytes) else cj(q),cwd=cwd,capture_output=True,timeout=120)
def call(q,cli=CLI):return invoke([sys.executable,'-I','-B',str(cli)],q)
def bind(q,lo=1,hi=1):
 r=invoke([sys.executable,'-B','-s','-m',B],q);assert r.returncode==0 and not r.stderr
 return dict(impact_request=q,impact_stdout_sha256=sha(r.stdout),min_observed_valid_references=lo,max_observed_valid_references=hi)
def one(before,after,children,lo=1,hi=1):
 def rows(v,k):return [x if type(x) is dict else {k:x} for x in v]
 return bind(dict(parents_before=rows(before,'private_parent'),parents_after=rows(after,'private_parent'),children=rows(children,'private_child'),parent_keys=['private_parent'],child_keys=['private_child']),lo,hi)
def examples():
 return {'new-unused':one(['private_A','private_B'],['private_A','private_B','private_C'],['private_A','private_B']),
 'duplicate-withheld':one(['private_A','private_B'],['private_A','private_B','private_C','private_C'],['private_A','private_B']),
 'typed':one([False,0,0.0,-0.0,'0'],[False,0,0.0,-0.0,'0'],[False,False,0,0.0,-0.0,'0'],1,1),
 'unresolved':one(['private_A','private_A',{'private_parent':None},{}],['private_A','private_B'],['private_A','private_A','private_C',{'private_child':None},{}],0,1),
 'empty':one([],[],[],0,0)}
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'private_',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_REVERSE_CARDINALITY_CONTRACT"}\n'))
 def test_new_unused(self):
  q=examples()['new-unused'];r=self.good(q)
  self.assertEqual(r['request_sha256'],sha(cj(q)));self.assertEqual(r['before']['qualification'],'satisfied_on_supplied_domain');self.assertEqual(r['after']['qualification'],'violated_on_qualified_domain')
  self.assertEqual(r['after']['degree_histogram'],{'0':1,'1':2});self.assertEqual(r['domain_transition']['not_present']['below'],1);self.assertEqual(r['original_fk_transition']['valid']['valid'],2)
 def test_duplicate_withheld(self):
  r=self.good(examples()['duplicate-withheld']);self.assertEqual(r['after']['qualification'],'withheld_unqualified_rows');self.assertEqual(r['after']['degree_histogram'],{'1':2});self.assertEqual(r['domain_transition']['not_present']['unqualified_duplicate'],1)
 def test_typed(self):
  r=self.good(examples()['typed']);self.assertEqual(r['before']['degree_histogram'],{'1':4,'2':1});self.assertEqual(r['before']['contract_counts'],{'below':0,'within':4,'above':1})
 def test_unresolved(self):
  r=self.good(examples()['unresolved']);self.assertEqual(r['before']['degree_histogram'],{});self.assertEqual(r['before']['parent_counts']['duplicate'],2);self.assertEqual(r['before']['child_counts']['ambiguous'],2);self.assertEqual(r['before']['qualification'],'withheld_unqualified_rows');self.assertEqual(r['after']['contract_counts']['above'],1);self.assertEqual(r['after']['child_counts']['orphan'],1)
 def test_empty(self):
  r=self.good(examples()['empty']);self.assertEqual(r['before']['qualification'],'empty_qualified_domain');self.assertEqual(r['before']['degree_histogram'],{});self.assertEqual(r['before']['valid_reference_rows'],0)
 def test_direct_oracle(self):
  def typed(x):return type(x).__name__,x.hex() if type(x) is float else x
  for q in examples().values():
   r=self.good(q);v=q['impact_request'];sets=[]
   for s in ('before','after'):
    pc=collections.Counter(typed(x['private_parent']) for x in v['parents_'+s] if x.get('private_parent') is not None)
    cc=collections.Counter(typed(x['private_child']) for x in v['children'] if x.get('private_child') is not None)
    hist=collections.Counter(str(cc[k]) for k,n in pc.items() if n==1)
    self.assertEqual(r[s]['degree_histogram'],dict(hist));self.assertEqual(r[s]['valid_reference_rows'],sum(cc[k] for k,n in pc.items() if n==1))
    sets.append({k:'unqualified_duplicate' if n>1 else 'below' if cc[k]<q['min_observed_valid_references'] else 'above' if cc[k]>q['max_observed_valid_references'] else 'within' for k,n in pc.items()})
   expected=collections.Counter((sets[0].get(k,'not_present'),sets[1].get(k,'not_present')) for k in sets[0].keys()|sets[1].keys())
   self.assertEqual({(a,b):n for a,x in r['domain_transition'].items() for b,n in x.items() if n},dict(expected))
 def test_bound_256_arity8(self):
  pk=[f'p{x}' for x in range(8)];ck=[f'c{x}' for x in range(8)]
  a=[dict.fromkeys(pk,i) for i in range(256)];b=[dict.fromkeys(ck,i) for i in range(256)]
  r=self.good(bind(dict(parents_before=a,parents_after=a,children=b,parent_keys=pk,child_keys=ck)));self.assertEqual(r['after']['degree_histogram'],{'1':256})
 def test_refusals(self):
  q=examples()['new-unused']
  for f in [lambda z:z.update(impact_stdout_sha256='0'*64),lambda z:z.update(min_observed_valid_references=2),lambda z:z.update(max_observed_valid_references=True),lambda z:z.update(extra=0),lambda z:z['impact_request']['children'].extend([{}]*256)]:
   a=copy.deepcopy(q);f(a);self.bad(a)
  self.bad(b'{"impact_request":{},"impact_request":{}}');self.bad(b' '*1060000)
 def test_dependency(self):
  q=examples()['new-unused']
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);entry.write_bytes(CLI.read_bytes());marker=root/'marker'
   pins=json.loads((P/'SOURCE_PINS.json').read_text())
   for x in pins:
    f=root/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/x['path']).read_bytes())
   for x in pins:
    f=root/x['path'];b=f.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();f.write_bytes(c+b' '*(len(b)-len(c)));z=call(q,entry);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());f.write_bytes(b)
if __name__=='__main__':unittest.main()
