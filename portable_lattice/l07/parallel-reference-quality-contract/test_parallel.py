import collections,copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'parallel_contract.py';FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=120)
def bind(children,relations,jv=1,jw=1):
 out=[]
 for p,pk,ck,ap,np,mv,mw in relations:
  q=dict(parents=p,parent_keys=pk,child_keys=ck,children=children);z=call(FK,q);assert z.returncode==0 and not z.stderr
  out.append(dict(parents=p,parent_keys=pk,child_keys=ck,stdout_sha256=sha(z.stdout),absent_policy=ap,null_policy=np,max_violating_rows=mv,max_withheld_rows=mw))
 return dict(children=children,relationships=out,max_any_violating_rows=jv,max_any_withheld_rows=jw)
def spec(values,ck,ap='violated',np='withheld',mv=1,mw=1):
 return ([{'private_parent':v} for v in values],['private_parent'],[ck],ap,np,mv,mw)
def cases():
 c=[{'private_a':'private_X','private_b':'private_X'},{'private_a':'private_Y','private_b':'private_Y'}]
 return {'cofailure':bind(c,[spec(['private_Y'],'private_a'),spec(['private_Y'],'private_b')]),
 'split':bind(c,[spec(['private_Y'],'private_a'),spec(['private_X'],'private_b')]),
 'mixed':bind([{'private_a':3},{'private_b':None},{'private_a':None,'private_b':3},{'private_a':1,'private_b':1}],[spec([1],'private_a','allowed','withheld',2,2),spec([1,1],'private_b','withheld','violated',2,2)],2,3),
 'typed':bind([{'private_a':x,'private_b':x} for x in [False,0,0.0,-0.0,'0']],[spec([False,0.0,'0'],'private_a',mv=3),spec([0,-0.0,'0'],'private_b',mv=3)],4,0),
 'empty':bind([],[spec([1],'private_a'),spec([1],'private_b')],0,0)}
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'private_',r.stdout);return json.loads(r.stdout)
 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_PARALLEL_REFERENCE_CONTRACT"}\n'))
 def test_cofailure_vs_split(self):
  q=cases();a=self.good(q['cofailure']);b=self.good(q['split'])
  self.assertEqual(a['request_sha256'],sha(cj(q['cofailure'])))
  self.assertEqual([x['violation_rows'] for x in a['relations']],[1,1]);self.assertEqual([x['violation_rows'] for x in b['relations']],[1,1]);self.assertEqual((a['any_violation_rows'],b['any_violation_rows']),(1,2));self.assertEqual(a['qualification'],'satisfied_on_supplied_budget');self.assertEqual(b['qualification'],'observed_budget_exceeded')
  self.assertEqual(a['pairwise'][0]['both_violation_rows'],1);self.assertEqual(b['pairwise'][0]['both_violation_rows'],0)
 def test_mixed_and_nonexclusive(self):
  r=self.good(cases()['mixed'])
  self.assertEqual(r['relations'][0]['allowed_nonapplicable_rows'],1);self.assertEqual(r['relations'][0]['actual_valid_rows'],1);self.assertEqual(r['relations'][1]['actual_valid_rows'],0);self.assertEqual(r['relations'][1]['original_child_counts']['ambiguous'],1)
  self.assertGreater(r['any_violation_and_withheld_rows'],0)
 def test_typed(self):
  r=self.good(cases()['typed']);self.assertEqual([x['actual_valid_rows'] for x in r['relations']],[3,3]);self.assertEqual(r['any_violation_rows'],4)
 def test_empty(self):
  r=self.good(cases()['empty']);self.assertEqual(r['qualification'],'empty_supplied_rows');self.assertEqual(r['row_mask_counts'],[])
 def test_direct_oracle(self):
  def t(v):return type(v).__name__,v.hex() if type(v) is float else v
  for q in cases().values():
   r=self.good(q);hist=collections.Counter();vrows=wrows=0
   for row in q['children']:
    masks=[0,0,0]
    for i,s in enumerate(q['relationships']):
     ck=s['child_keys'][0];pk=s['parent_keys'][0]
     if ck not in row:status=s['absent_policy']
     elif row[ck] is None:status=s['null_policy']
     else:
      n=sum(pk in p and p[pk] is not None and t(p[pk])==t(row[ck]) for p in s['parents']);status='valid' if n==1 else 'withheld' if n>1 else 'violated'
     if status!='valid':masks[['violated','withheld','allowed'].index(status)]|=1<<i
    hist[tuple(masks)]+=1;vrows+=bool(masks[0]);wrows+=bool(masks[1])
   self.assertEqual(r['row_mask_counts'],[dict(violation_mask=v,withheld_mask=w,allowed_mask=a,row_count=n) for (v,w,a),n in sorted(hist.items())]);self.assertEqual((r['any_violation_rows'],r['any_withheld_rows']),(vrows,wrows))
 def test_4_relationships_256_arity8(self):
  keys=[f'k{i}' for i in range(8)];p=[dict.fromkeys(keys,i) for i in range(256)];relations=[(p,keys,keys,'allowed','withheld',0,0)]*4
  r=self.good(bind(p,relations,0,0));self.assertEqual(r['row_mask_counts'],[dict(violation_mask=0,withheld_mask=0,allowed_mask=0,row_count=256)])
 def test_refusals(self):
  q=cases()['cofailure']
  for fn in (lambda z:z['relationships'][0].update(stdout_sha256='0'*64),lambda z:z['relationships'][0].update(absent_policy='valid'),lambda z:z.update(max_any_violating_rows=True),lambda z:z.update(max_any_withheld_rows=257),lambda z:z.update(relationships=z['relationships']*3),lambda z:z['children'].append({'private_a':1})):
   x=copy.deepcopy(q);fn(x);self.bad(x)
  self.bad(b'{"children":[],"children":[]}')
 def test_pin_refusal(self):
  q=cases()['cofailure']
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);entry.write_bytes(CLI.read_bytes());marker=root/'marker';f=root/FK.relative_to(ROOT);f.parent.mkdir(parents=True,exist_ok=True);b=FK.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();f.write_bytes(c+b' '*(len(b)-len(c)));z=call(entry,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
