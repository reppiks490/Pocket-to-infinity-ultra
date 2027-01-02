import collections,copy,hashlib,json,math,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'change_decomposition.py';CELLS=('c0p0','c0p1','c1p0','c1p1')
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):return json.loads((P/(n+'.json')).read_bytes())
def call(q,entry=ENTRY):return subprocess.run([sys.executable,'-I','-B',str(entry)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=180)
def equal(x,y):
 return type(x) is type(y) and x==y and (type(x) is not float or x!=0 or math.copysign(1,x)==math.copysign(1,y))
def direct(q):
 masks=[];amb=collections.Counter()
 for c in q['children']:
  m=[0,0,0]
  for i,s in enumerate(q['relationships']):
   ck=s['child_keys'];pk=s['parent_keys']
   if any(k not in c for k in ck):status=s['absent_policy']
   elif any(c[k] is None for k in ck):status=s['null_policy']
   else:
    n=sum(all(k in p and p[k] is not None and equal(p[k],c[j]) for k,j in zip(pk,ck)) for p in s['parents'])
    status='valid' if n==1 else 'violated' if n==0 else 'withheld';amb[i]+=n>1
   if status!='valid':m[('violated','withheld','allowed').index(status)]|=1<<i
  masks.append(tuple(m))
 return masks,amb
def effects(a,b,c,d):
 return d-a,c-a,d-b,b-a,d-c,d-b-c+a,Fraction(c-a+d-b,2),Fraction(b-a+d-c,2)
def check_effect(z,vals):
 a,b,c,d=vals;n,x,y,u,v,i,j,k=effects(*vals)
 assert [z['endpoint_net'],z['child_change_fixed_parent0'],z['child_change_fixed_parent1'],z['parent_change_fixed_child0'],z['parent_change_fixed_child1'],z['interaction']]==[n,x,y,u,v,i]
 assert Fraction(**z['symmetric_child_component'])==j and Fraction(**z['symmetric_parent_component'])==k and z['cell_counts']==vals
def good(n):
 q=load(n);z=call(q);assert (z.returncode,z.stderr)==(0,b'');a=json.loads(z.stdout);assert a['request_sha256']==sha(cj(q));assert a['cell_stdout_sha256']==[q['cells'][k]['stdout_sha256'] for k in CELLS]
 assert a['cell_scope']==['supplied_endpoint_0','cross_combination','cross_combination','supplied_endpoint_1']
 results=[direct(q['cells'][k]['request']) for k in CELLS];m=[x[0] for x in results]
 joint=collections.Counter((m[0][i],m[1][i],m[2][j],m[3][j]) for i,j in q['row_pairs'])
 assert a['paired_cell_mask_counts']==[dict(cell_masks=[list(z) for z in key],row_count=ct) for key,ct in sorted(joint.items())]
 ops={'any_violation_rows':lambda v,w,a:bool(v),'any_withheld_rows':lambda v,w,a:bool(w),'any_violation_and_withheld_rows':lambda v,w,a:bool(v and w),'violation_only_rows':lambda v,w,a:bool(v and not w),'withheld_only_rows':lambda v,w,a:bool(w and not v),'neither_violation_nor_withheld_rows':lambda v,w,a:not(v or w),'all_relationships_actual_valid_rows':lambda v,w,a:not(v or w or a)}
 for k,f in ops.items():check_effect(a['global_effects'][k],[sum(f(*t) for t in x) for x in m])
 for i,r in enumerate(a['relation_effects']):
  b=1<<i;ops={'actual_valid_rows':lambda v,w,a:not((v|w|a)&b),'violation_rows':lambda v,w,a:bool(v&b),'withheld_rows':lambda v,w,a:bool(w&b),'allowed_nonapplicable_rows':lambda v,w,a:bool(a&b)}
  for k,f in ops.items():check_effect(r['effects'][k],[sum(f(*t) for t in x) for x in m])
  check_effect(r['ambiguity_effect'],[x[1][i] for x in results])
 for r in a['pairwise_effects']:
  x,y=1<<r['left_ordinal'],1<<r['right_ordinal'];ops={'both_violation_rows':lambda v,w,a:bool(v&x and v&y),'both_withheld_rows':lambda v,w,a:bool(w&x and w&y),'left_violation_right_withheld_rows':lambda v,w,a:bool(v&x and w&y),'right_violation_left_withheld_rows':lambda v,w,a:bool(v&y and w&x)}
  for k,f in ops.items():check_effect(r['effects'][k],[sum(f(*t) for t in z) for z in m])
 return a
class Tests(unittest.TestCase):
 def test_cross_failure(self):
  r=good('cross-failure');e=r['global_effects']['any_violation_rows'];self.assertEqual(e['cell_counts'],[0,1,1,0]);self.assertEqual(e['endpoint_net'],0);self.assertEqual(e['interaction'],-2);self.assertEqual(r['cell_qualification'],['satisfied_on_supplied_budget','observed_budget_exceeded','observed_budget_exceeded','satisfied_on_supplied_budget'])
 def test_cofailure(self):
  r=good('cofailure');self.assertEqual([x['effects']['violation_rows']['cell_counts'] for x in r['relation_effects']],[[1]*4,[1]*4]);self.assertEqual(r['global_effects']['any_violation_rows']['cell_counts'],[1,2,2,1])
 def test_typed_ambiguity(self):
  r=good('typed-ambiguity');self.assertEqual(r['relation_effects'][0]['ambiguity_effect']['cell_counts'],[1,0,1,0]);self.assertGreater(sum(r['global_effects']['any_withheld_rows']['cell_counts']),0)
 def test_reordered(self):
  r=good('reordered');self.assertTrue(all(len({tuple(v) for v in z['cell_masks']})==1 for z in r['paired_cell_mask_counts']))
 def test_empty(self):
  r=good('empty');self.assertEqual(r['paired_cell_mask_counts'],[]);self.assertEqual(r['cell_qualification'],['empty_supplied_rows']*4)
 def test_refusals(self):
  q=load('cofailure')
  for f in (lambda z:z['cells']['c0p1'].update(stdout_sha256='0'*64),lambda z:z['cells'].update(c0p1=z['cells']['c1p1']),lambda z:z['cells']['c0p1']['request']['relationships'][0].update(absent_policy='withheld'),lambda z:z['row_pairs'].__setitem__(1,[1,0]),lambda z:z['row_pairs'].__setitem__(0,[True,0])):
   x=copy.deepcopy(q);f(x);p=call(x);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"INVALID_REFERENCE_CHANGE_DECOMPOSITION"}\n'))
  for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff'):
   p=call(raw);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_pair_mapping_matters(self):
  q=load('reordered');a=json.loads(call(q).stdout);q['row_pairs']=[[0,0],[1,1]];b=json.loads(call(q).stdout);self.assertNotEqual(a['request_sha256'],b['request_sha256']);self.assertEqual(a['global_effects'],b['global_effects']);self.assertNotEqual(a['paired_cell_mask_counts'],b['paired_cell_mask_counts'])
 def test_max_rows_relations_arity(self):
  # Four actual P cells, four composite relationships each, 256 child/parent rows, 8-key tuple.
  keys=[f'k{i}' for i in range(8)];fk=ROOT/'portable_lattice/l07/foreign_key_audit.py';parallel=ROOT/'portable_lattice/l07/parallel-reference-quality-contract/parallel_contract.py'
  a=[dict.fromkeys(keys,i) for i in range(256)];b=[dict.fromkeys(keys,i+1) for i in range(256)]
  cells={}
  for label,children,parents in [('c0p0',a,a),('c0p1',a,b),('c1p0',b,a),('c1p1',b,b)]:
   raw=dict(parents=parents,children=children,parent_keys=keys,child_keys=keys);f=call(raw,fk);self.assertEqual((f.returncode,f.stderr),(0,b''))
   r=dict(parents=parents,parent_keys=keys,child_keys=keys,stdout_sha256=sha(f.stdout),absent_policy='allowed',null_policy='withheld',max_violating_rows=0,max_withheld_rows=0)
   req=dict(children=children,relationships=[copy.deepcopy(r) for _ in range(4)],max_any_violating_rows=0,max_any_withheld_rows=0);z=call(req,parallel);self.assertEqual((z.returncode,z.stderr),(0,b''))
   cells[label]=dict(request=req,stdout_sha256=sha(z.stdout))
  q=dict(cells=cells,row_pairs=[[i,i] for i in range(256)]);z=call(q);self.assertEqual((z.returncode,z.stderr),(0,b''));r=json.loads(z.stdout)
  self.assertEqual(r['supplied_pair_count'],256);self.assertEqual(r['global_effects']['any_violation_rows']['cell_counts'],[0,1,1,0]);self.assertEqual(r['global_effects']['all_relationships_actual_valid_rows']['cell_counts'],[256,255,255,256])
  self.assertEqual(len(r['relation_effects']),4);self.assertEqual(len(r['pairwise_effects']),6)
  # Expected independent by ordinal: c0 row0 and c1 row255 lack the opposing composite key.
  expected=collections.Counter(tuple((15,0,0) if (cell==1 and i==0) or (cell==2 and i==255) else (0,0,0) for cell in range(4)) for i in range(256))
  self.assertEqual(r['paired_cell_mask_counts'],[dict(cell_masks=[list(v) for v in k],row_count=n) for k,n in sorted(expected.items())])
  for x in r['relation_effects']:self.assertEqual(x['effects']['violation_rows']['cell_counts'],[0,1,1,0])
  for x in r['pairwise_effects']:self.assertEqual(x['effects']['both_violation_rows']['cell_counts'],[0,1,1,0])
 def test_parent_axis_drift_valid_cell(self):
  q=load('cross-failure');q['cells']['c1p0']=copy.deepcopy(q['cells']['c1p1'])
  # This replacement is an actual valid independently bound P request with same child axis
  # and policy, but incompatible parent0 array. Reject the comparison specifically.
  p=call(q['cells']['c1p0']['request'],ROOT/'portable_lattice/l07/parallel-reference-quality-contract/parallel_contract.py');self.assertEqual((p.returncode,p.stderr),(0,b''));self.assertEqual(sha(p.stdout),q['cells']['c1p0']['stdout_sha256'])
  r=call(q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_REFERENCE_CHANGE_DECOMPOSITION"}\n'))
 def test_pins(self):
  q=load('cross-failure');pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);e=root/ENTRY.relative_to(ROOT);e.parent.mkdir(parents=True);e.write_bytes(ENTRY.read_bytes());marker=root/'marker'
   for x in pins:
    f=root/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/x['path']).read_bytes())
   self.assertEqual(call(q,e).returncode,0)
   for x in pins:
    f=root/x['path'];b=f.read_bytes();c=('open('+repr(str(marker))+').close()\n').encode();f.write_bytes(c+b' '*(len(b)-len(c)));r=call(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());f.unlink();r=call(q,e);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));f.write_bytes(b)
if __name__=='__main__':unittest.main()
