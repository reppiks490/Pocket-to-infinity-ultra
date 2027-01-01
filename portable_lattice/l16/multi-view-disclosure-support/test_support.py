from pathlib import Path
from collections import Counter
from itertools import combinations
import base64,copy,hashlib,importlib.util,json,shutil,subprocess,sys,tempfile,unittest
P=Path(__file__).resolve().parent;ROOT=P.parents[2];CLI=P/'support.py';BASE=ROOT/'portable_lattice/l16'
D=BASE/'physical-line-proof/physical_proof.py';E=BASE/'byte-range-cover/byte_range_cover.py';H=BASE/'partition-seam-audit/partition_seam.py';J=BASE/'multi-window-seam-custody/window_custody.py';L=BASE/'window-evidence-quality-contract/window_quality.py'
STATES=('accepted_verified','rejected_verified','within_window_unverified','undeclared_gap')
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def dig(x):return sha(canon(x))
def call(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=320)
def actual(p,q):
 r=call(p,q);assert(r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);v=json.loads(r.stdout);assert canon(v)+b'\n'==r.stdout;return v,sha(r.stdout)
def frame(n):return n.to_bytes(8,'big')
def hh(tag,*v):return hashlib.sha256(b'L16-PHYSICAL-LINE-v1\0'+tag+b'\0'+b''.join(v)).digest()
def proof(lines,selected):
 # Independent literal framing for known synthetic {} and [] physical rows.
 raw=b''.join(lines);m=[];offset=0;leaves=[]
 for i,b in enumerate(lines,1):
  accepted=b.startswith(b'{}');z=dict(line=i,offset=offset,length=len(b),sha256=sha(b),status='accepted' if accepted else 'rejected',terminated_by_lf=b.endswith(b'\n'));reason=b'' if accepted else b'not_object'
  if not accepted:z['reason']=reason.decode()
  leaves.append(hh(b'line',frame(i),frame(offset),frame(len(b)),bytes.fromhex(z['sha256']),b'A' if accepted else b'R',frame(len(reason))+reason,b'\1' if z['terminated_by_lf'] else b'\0'));m.append(z);offset+=len(b)
 tree=[leaves]
 while len(tree[-1])>1:
  v=tree[-1];level=len(tree);tree.append([hh(b'pair',frame(level),frame(i//2),v[i],v[i+1]) if i+1<len(v) else hh(b'odd',frame(level),frame(i//2),v[i]) for i in range(0,len(v),2)])
 counts=dict(lines=len(m),accepted=sum(x['status']=='accepted' for x in m),rejected=sum(x['status']=='rejected' for x in m));root=hh(b'root',bytes.fromhex(sha(raw)),frame(len(raw)),frame(counts['lines']),frame(counts['accepted']),frame(counts['rejected']),tree[-1][0]).hex()
 known={i-1 for i in selected};siblings=[]
 for l,level in enumerate(tree[:-1]):
  parents={j//2 for j in known}
  for p in sorted(parents):
   for j in(2*p,2*p+1):
    if j<len(level) and j not in known:siblings.append(dict(level=l,index=j,sha256=level[j].hex()))
  known=parents
 p=dict(schema='l16-physical-line-proof-v1',root_sha256=root,source_sha256=sha(raw),total_bytes=len(raw),counts=counts,selected_lines=[m[i-1] for i in sorted(selected)],siblings=siblings)
 return dict(operation='verify',expected_root=root,proof=p,selected_raw_lines=[dict(line=i,base64=base64.b64encode(lines[i-1]).decode('ascii')) for i in sorted(selected)])
def band(a,b):return dict(start_offset=a,end_offset_exclusive=b,max_withheld_bytes=b-a,max_undeclared_gap_bytes=b-a,max_rejected_bytes=0)
def view(lines,blocks,bands,expected):
 ws=[];root=None
 for a,b,ords in blocks:
  p=proof(lines,ords);root=p['expected_root'];r=dict(range_id='synthetic-clip',start_offset=a,end_offset_exclusive=b)
  d=dict(physical_request=p,verification_receipt_sha256=dig(actual(D,p)[0]),ranges=[r]);h=dict(expected_root=root,target=dict(start_offset=a,end_offset_exclusive=b),partitions=[dict(range=r,disclosure=dict(cover_request=d,cover_receipt_sha256=dig(actual(E,d)[0])))])
  ws.append(dict(seam_request=h,seam_receipt_sha256=dig(actual(H,h)[0])))
 q=dict(expected_root=root,expected_range=dict(start_offset=expected[0],end_offset_exclusive=expected[1]),windows=ws);l=dict(window_request=q,window_receipt_sha256=dig(actual(J,q)[0]),bands=bands)
 return dict(request=l,stdout_sha256=actual(L,l)[1])
def cases(mode):
 if mode in ('star','triangle','four'):
  lines=[b'{}\n']*4;sets={'star':[(1,2),(1,3),(1,4)],'triangle':[(1,2),(2,3),(1,3)],'four':[(1,2),(1,3),(1,4),(2,3)]}[mode]
  return dict(minimum_view_count=3 if mode!='four' else 2,views=[view(lines,[(0,6,s),(6,12,s)],[band(0,6),band(6,12)],(0,12)) for s in sets])
 if mode=='unknown':
  lines=[b'{}\n']*4;blocks=[[(0,3,[4]),(3,9,[4])],[(0,4,[4]),(4,9,[4])],[(0,2,[4]),(5,9,[4])]]
  return dict(minimum_view_count=2,views=[view(lines,s,[band(0,9)],(0,9)) for s in blocks])
 lines=[b'{}\n',b'[]\r\n',b'{}\n'];blocks=[[(0,4,[1,2]),(4,10,[3])],[(0,3,[1]),(7,10,[3])],[(0,7,[2]),(7,10,[3])]]
 return dict(minimum_view_count=2,views=[view(lines,s,[band(0,5),band(5,10)],(0,10)) for s in blocks])
def dense(q):
 w=q['window_request'];a,b=w['expected_range']['start_offset'],w['expected_range']['end_offset_exclusive'];assert b-a<=64
 out={i:STATES[3] for i in range(a,b)}
 for block in w['windows']:
  for p in block['seam_request']['partitions']:
   lo,hi=p['range']['start_offset'],p['range']['end_offset_exclusive']
   for i in range(lo,hi):
    out[i]=STATES[2]
    if p['disclosure'] is not None:
     for line in p['disclosure']['cover_request']['physical_request']['proof']['selected_lines']:
      if line['offset']<=i<line['offset']+line['length']:out[i]=line['status']+'_verified'
 return out
def good(q):
 r=call(CLI,q);assert (r.returncode,r.stderr)==(0,b''),(r.returncode,r.stderr);a=json.loads(r.stdout)
 for token in (b'selected_raw_lines',b'base64',b'root_sha256',b'line_sha256',b'selected_lines'):assert token not in r.stdout
 views=[x['request'] for x in q['views']];dense_views=[dense(x) for x in views];k=q['minimum_view_count'];n=len(views)
 assert len(a['bands'])==len(views[0]['bands']) and len(a['view_stdout_sha256'])==len(a['view_qualifications'])==a['view_count']==n
 for b,o in zip(views[0]['bands']+[None],a['bands']+[a['global_summary']]):
  coords=[i for i in dense_views[0] if b is None or b['start_offset']<=i<b['end_offset_exclusive']];t=[tuple(x[i] for x in dense_views) for i in coords];c=Counter(t)
  assert {tuple(x['states']):x['bytes'] for x in o['patterns']}==dict(c)
  assert len(o['leave_one_out'])==len(o['views'])==n and len(o['pair_intersections'])==n*(n-1)//2
  for j,v in enumerate(o['views']):
   assert v['view_ordinal']==j and all(v[s+'_bytes']==sum(r[j]==s for r in t) for s in STATES)
  qcount=lambda r:sum(x in STATES[:2] for x in r)
  assert o['verified_union_bytes']==sum(qcount(r)>0 for r in t);assert o['verified_at_least_k_bytes']==sum(qcount(r)>=k for r in t)
  assert o['fragile_at_k_bytes']==sum(qcount(r)==k for r in t);assert o['robust_after_any_one_omitted_bytes']==sum(qcount(r)>k for r in t)
  assert o['rejected_lower_bytes']==sum(STATES[1] in r for r in t);assert o['rejected_upper_bytes']==sum(STATES[1] in r or qcount(r)==0 for r in t)
  for p in o['pair_intersections']:
   x,y=p['left_view'],p['right_view'];assert p['verified_intersection_bytes']==sum(r[x] in STATES[:2] and r[y] in STATES[:2] for r in t)
  for j,z in enumerate(o['leave_one_out']):
   assert z['omitted_view']==j;assert z['verified_union_bytes']==sum(qcount(r[:j]+r[j+1:])>0 for r in t);assert z['verified_at_least_k_bytes']==sum(qcount(r[:j]+r[j+1:])>=k for r in t)
 return a
class Tests(unittest.TestCase):
 def test_star_triangle(self):
  x=good(cases('star'))['global_summary'];y=good(cases('triangle'))['global_summary']
  self.assertEqual([p['verified_intersection_bytes'] for p in x['pair_intersections']],[3,3,3]);self.assertEqual(x['pair_intersections'],y['pair_intersections']);self.assertEqual((x['verified_union_bytes'],y['verified_union_bytes'],x['verified_at_least_k_bytes'],y['verified_at_least_k_bytes']),(12,9,3,0))
 def test_leave_one_out(self):
  x=cases('star');x['minimum_view_count']=2;y=cases('triangle');y['minimum_view_count']=2
  a=good(x)['global_summary'];b=good(y)['global_summary'];self.assertEqual((a['robust_after_any_one_omitted_bytes'],b['robust_after_any_one_omitted_bytes'],a['fragile_at_k_bytes'],b['fragile_at_k_bytes']),(3,0,0,9))
 def test_mixed_partial(self):
  a=good(cases('mixed'))['global_summary'];self.assertEqual((a['rejected_lower_bytes'],a['rejected_upper_bytes']),(4,4));self.assertEqual(a['verified_union_bytes'],10)
 def test_all_unknown(self):
  a=good(cases('unknown'))['global_summary'];self.assertEqual((a['verified_union_bytes'],a['rejected_lower_bytes'],a['rejected_upper_bytes']),(0,0,9));self.assertEqual(a['never_verified_bytes'],9)
 def test_four_views(self):
  a=good(cases('four'))['global_summary'];self.assertEqual(len(a['leave_one_out']),4);self.assertEqual(len(a['pair_intersections']),6)
 def test_refusals(self):
  q=cases('star')
  for f in (lambda x:x.update(minimum_view_count=4),lambda x:x.update(minimum_view_count=True),lambda x:x['views'][0].update(stdout_sha256='0'*64),lambda x:x['views'][1]['request']['window_request'].update(expected_root='0'*64),lambda x:x['views'][1]['request']['bands'][0].update(max_rejected_bytes=1),lambda x:x['views'].__setitem__(1,copy.deepcopy(x['views'][0])),lambda x:x['views'].pop()):
   z=copy.deepcopy(q);f(z);r=call(CLI,z);self.assertEqual((r.returncode,r.stdout),(2,b''))
  for b in (b'{"x":1,"x":2}',b'{"x":1.2}',b'\xff'):r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_contradiction_guard(self):
  spec=importlib.util.spec_from_file_location('fixed_support',CLI);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
  x=([(0,1)],[(0,1,STATES[0],b'a')]);y=([(0,1)],[(0,1,STATES[1],b'a')]);z=([(0,1)],[(0,1,STATES[0],b'b')])
  for v in (y,z):
   with self.assertRaises(ValueError):m.patterns([x,v,x],0,1)
 def test_malformed_root_cross_view_geometry(self):
  q=json.loads((P/'malformed-root-repro.json').read_bytes());positions=[]
  for item in q['views']:
   r,h=actual(L,item['request']);self.assertEqual(h,item['stdout_sha256']);self.assertGreater(r['totals']['covered_bytes'],0)
   line=item['request']['window_request']['windows'][0]['seam_request']['partitions'][0]['disclosure']['cover_request']['physical_request']['proof']['selected_lines'][0]
   positions.append((line['line'],line['offset'],line['length']))
  self.assertEqual(positions,[(1,0,3),(2,2,3),(3,6,3)])
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"INVALID_DISCLOSURE_SUPPORT"}\n'))
 def test_all_pins(self):
  q=cases('star');pins=json.loads((P/'SOURCE_PINS.json').read_bytes())
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);c=root/CLI.relative_to(ROOT);c.parent.mkdir(parents=True);shutil.copyfile(CLI,c)
   for x in pins:
    p=root/x['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/x['path'],p)
   self.assertEqual(call(c,q).returncode,0)
   for x in pins:
    p=root/x['path'];old=p.read_bytes();marker=root/'marker';code=('open('+repr(str(marker))+').close()\n').encode();p.write_bytes(code+b' '*(len(old)-len(code)));r=call(c,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.unlink();r=call(c,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));p.write_bytes(old)
if __name__=='__main__':unittest.main()
