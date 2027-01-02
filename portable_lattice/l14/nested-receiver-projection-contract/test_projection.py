import copy,hashlib,json,runpy,subprocess,sys,tempfile,unittest
from functools import lru_cache
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'nested_projection.py'
N=runpy.run_path(str(P/'fixture_nested.py'));R=runpy.run_path(str(P/'fixture_receiver.py'))
G=ROOT/'portable_lattice/l15/multi-collection-co-conformance/joint_collection.py';O=ROOT/'portable_lattice/l14/disjoint-receiver-quality-rollup/quality_rollup.py'
def cj(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=540)
def bind(path,q):
 z=call(path,q);assert z.returncode==0 and not z.stderr,z.stderr;return dict(request=q,stdout_sha256=sha(z.stdout))
@lru_cache(maxsize=1)
def docs():
 return [{'left':[{}],'right':[{}],'private-v':'private-a','private-n':None},{'left':[],'right':[],'private-v':'private-b','private-n':False}]
def nested(ds,strict=False,physical_gap=False):
 raw=N['enc']([ds[0]])+b'\r\n\xff\n'+N['enc']([ds[1]]) if physical_gap else None
 return bind(G,N['pair'](ds,ds,braw=raw,policy='strict_no_rejected' if strict else 'accepted_only'))
def receiver(rows,changed=None,header=False,both_changed=False):
 hs=['private-h1','private-h2'];bundle,_=R['run'](R['I'],dict(operation='encode',table=dict(headers=hs,rows=rows)));t=[x.split(',') for x in bundle['transport'].splitlines()];orders=[[1],[0]];parts=[]
 for i,o in enumerate(orders):
  rr=[rows[j][::-1] for j in o]
  if o[0]==changed:
   rr[0][1]='private-altered'
   if both_changed:rr[0][0]=True
  parts.append(R['part'](bundle,t,hs,rows,o,rr,cap=2,withhold='header' if header and i==0 else None))
 q=dict(target_order=[1,0],partitions=parts,global_limits=dict(max_changed_cells=4,max_type_changed_cells=4,max_changed_cells_per_row=2,column_limits=[dict(original_column=0,max_same_type_changed=2,max_type_changed=2)]))
 return bind(O,q)
def envelope(ng,ro,physical_gap=False):
 return dict(nested=ng,receiver=ro,nested_side='before',column_paths=[[{'key':'private-v'}],[{'key':'private-n'}]],bindings=[dict(physical_line_ordinal=1,target_row_ordinal=0),dict(physical_line_ordinal=3 if physical_gap else 2,target_row_ordinal=1)])
@lru_cache(maxsize=1)
def cases():
 ds=docs();rows=[[d['private-v'],d['private-n']] for d in ds];ng=nested(ds)
 return {'conforming-mismatch':envelope(ng,receiver(rows,0)),'nonconforming-mismatch':envelope(ng,receiver(rows,1)),'typed-mismatch':envelope(ng,receiver([[rows[0][0],None],[rows[1][0],0]])),'shape-withheld':envelope(ng,receiver(rows,header=True)),'literal-null-missing':envelope(nested([ds[0],{k:v for k,v in ds[1].items() if k!='private-n'}]),receiver([[rows[0][0],None],[rows[1][0],None]]))}
class Tests(unittest.TestCase):
 def good(self,q):
  z=call(CLI,q);self.assertEqual((z.returncode,z.stderr),(0,b''));self.assertNotIn(b'private-',z.stdout);self.assertNotIn(b'L14_',z.stdout);return json.loads(z.stdout)
 def bad(self,q):
  z=call(CLI,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"INVALID_NESTED_RECEIVER_PROJECTION"}\n'))
 def test_distinct_mapped_mismatch(self):
  q=cases();a=self.good(q['conforming-mismatch']);b=self.good(q['nonconforming-mismatch'])
  self.assertEqual(a['request_sha256'],sha(cj(q['conforming-mismatch'])))
  self.assertEqual(a['receiver_global_cell_counts'],b['receiver_global_cell_counts']);self.assertEqual(a['nested_joint_counts'],b['nested_joint_counts']);self.assertEqual(a['projection_verified_count'],2)
  self.assertEqual(a['joint_matrix']['met']['met']['same_type_only_changed'],1);self.assertEqual(b['joint_matrix']['not_met']['not_met']['same_type_only_changed'],1)
  # Independent test oracle: use known source docs, original table values
  # from literal paths, actual codec decoding and caller ordinal mapping.
  for name,out in [('conforming-mismatch',a),('nonconforming-mismatch',b)]:
   req=q[name];ds=docs();expected=[[d['private-v'],d['private-n']] for d in ds];want={x:{y:dict.fromkeys(('unchanged','same_type_only_changed','any_type_changed'),0) for y in ('met','not_met','withheld')} for x in ('met','not_met','withheld')}
   for p in req['receiver']['request']['partitions']:
    c=p['request']['column_request'];o=c['ordered_request'];perm=c['received_column_order'];actual_rows=R['run'](R['I'],dict(operation='decode',**o['received']))[0]['rows']
    for j,received in zip(o['ordered_expected_ordinals'],actual_rows):
     i=next(b['physical_line_ordinal']-1 for b in req['bindings'] if b['target_row_ordinal']==j)
     original=[expected[i][k] for k in perm];diffs=[(x,y) for x,y in zip(original,received) if cj(x)!=cj(y)]
     k='any_type_changed' if any(type(x)is not type(y) for x,y in diffs) else 'same_type_only_changed' if diffs else 'unchanged'
     a1,b1=[N['status'](ds[i],req['nested']['request'][s]['request']['collection_path'],req['nested']['request'][s]['request']['raw_cardinality'],req['nested']['request'][s]['request']['object_cardinality']) for s in ('left','right')];want[a1][b1][k]+=1
   self.assertEqual(out['joint_matrix'],want)
  # An AFTER nomination checks the actual different selected-side docs,
  # and any type-changed row takes precedence over same-type-only even
  # when both change classes occur in that exact projected row.
  after=copy.deepcopy(docs());before=copy.deepcopy(after)
  before[0]['private-v']='private-old-a';before[1]['private-v']='private-old-b'
  before[0]['left']=[];before[0]['right']=[];before[1]['left']=[{}];before[1]['right']=[{}]
  ng=bind(G,N['pair'](before,after))
  ro=receiver([[d['private-v'],d['private-n']] for d in after],changed=0,both_changed=True)
  q2=envelope(ng,ro);q2['nested_side']='after'
  r=self.good(q2);self.assertEqual(r['projection_verified_count'],2)
  self.assertEqual(r['joint_matrix']['met']['met']['any_type_changed'],1)
  self.assertEqual(r['joint_matrix']['met']['met']['same_type_only_changed'],0)
  self.assertEqual(r['projection_bound_receiver_cell_counts']['same_type_changed'],1)
  self.assertEqual(r['projection_bound_receiver_cell_counts']['type_changed'],1)
  q2['nested_side']='before';r=self.good(q2);self.assertEqual(r['projection_mismatch_count'],2);self.assertEqual(r['projection_verified_count'],0)
 def test_typed_and_null(self):
  a=self.good(cases()['typed-mismatch']);b=self.good(cases()['literal-null-missing'])
  self.assertEqual((a['projection_verified_count'],a['projection_mismatch_count']),(1,1));self.assertEqual((b['projection_verified_count'],b['projection_unavailable_count']),(1,1));self.assertEqual(b['joint_matrix']['met']['met']['unchanged'],1)
  self.assertEqual(b['verified_literal_null_cells'],1)
  non_scalar=copy.deepcopy(cases()['conforming-mismatch']);non_scalar['column_paths'][0]=[{'key':'left'}]
  r=self.good(non_scalar);self.assertEqual(r['projection_unavailable_count'],2);self.assertEqual(r['projection_unavailable_reasons']['non_scalar_or_unrepresentable'],2)
  # Literal numeric object key and explicit array index do not imply flattening.
  ds=copy.deepcopy(docs())
  for d in ds:d['private-v']={'0':[d['private-v']]}
  q=envelope(nested(ds),cases()['conforming-mismatch']['receiver']);q['column_paths'][0]=[{'key':'private-v'},{'key':'0'},{'index':0}]
  r=self.good(q);self.assertEqual(r['projection_verified_count'],2)
  q['column_paths'][0][-1]={'index':1};r=self.good(q);self.assertEqual(r['projection_unavailable_reasons']['missing_or_wrong_path'],2)
 def test_receiver_withheld(self):
  r=self.good(cases()['shape-withheld']);self.assertIsNone(r['joint_matrix']);self.assertEqual(r['mapping_withheld_count'],2)
 def test_selected_gap_and_strict(self):
  ds=docs();ro=cases()['conforming-mismatch']['receiver'];a=self.good(envelope(nested(ds,physical_gap=True),ro,physical_gap=True));self.assertEqual(a['projection_verified_count'],2);self.assertEqual(a['rejected_physical_lines'],1)
  b=self.good(envelope(nested(ds,strict=True,physical_gap=True),ro,physical_gap=True));self.assertIsNone(b['joint_matrix']);self.assertEqual(b['mapping_withheld_count'],2)
  q=envelope(nested(ds,physical_gap=True),ro,physical_gap=True);q['bindings'][1]['physical_line_ordinal']=2;self.bad(q)
 def test_explicit_unmatched(self):
  q=copy.deepcopy(cases()['nonconforming-mismatch']);q['bindings']=q['bindings'][:1];r=self.good(q);self.assertEqual((r['unmapped_accepted_documents'],r['unmapped_target_rows'],r['projection_verified_count']),(1,1,1))
 def test_scope_refusals(self):
  q=cases()['conforming-mismatch']
  for f in (lambda z:z['nested'].update(stdout_sha256='0'*64),lambda z:z['receiver'].update(stdout_sha256='0'*64),lambda z:z['bindings'][1].update(target_row_ordinal=0),lambda z:z['bindings'][1].update(physical_line_ordinal=1),lambda z:z['column_paths'].__setitem__(0,[{'any_index':True}]),lambda z:z.update(nested_side='guess')):
   a=copy.deepcopy(q);f(a);self.bad(a)
  self.bad(b'{"bindings":[],"bindings":[]}')
 def test_pin_refusal(self):
  q=cases()['conforming-mismatch'];pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);entry.write_bytes(CLI.read_bytes());marker=root/'marker'
   for x in pins:
    if x['role']!='runtime':continue
    f=root/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/x['path']).read_bytes())
   for x in pins:
    if x['role']!='runtime':continue
    f=root/x['path'];b=f.read_bytes();code=('open('+repr(str(marker))+').close()\n').encode();f.write_bytes(code+b' '*(len(b)-len(code)));z=call(entry,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());f.write_bytes(b)
if __name__=='__main__':unittest.main()
