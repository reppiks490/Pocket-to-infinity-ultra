import base64,copy,hashlib,json,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
P=Path(__file__).resolve().parent;ROOT=P.parents[2];ENTRY=P/'custody_co_conformance.py';G=ROOT/'portable_lattice/l15/multi-collection-co-conformance/joint_collection.py';N=ROOT/'portable_lattice/l16/multi-view-disclosure-support/support.py'
E=ROOT/'portable_lattice/l15/collection-cardinality-reconciliation/collection_cardinality.py';C=ROOT/'portable_lattice/l15/source-bound-joint/source_bound.py';A=ROOT/'portable_lattice/l15/parent-context/parent_context.py';RES=ROOT/'portable_lattice/l16/stream-resume/stream_resume.py'
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(p,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(p)],input=canon(q) if raw is None else raw,capture_output=True,timeout=180)
def actual(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def digest(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return sha(r.stdout)
def fr(n,d):return dict(numerator=n,denominator=d)
def frac(v):return Fraction(v['numerator'],v['denominator'])
def chunk(data,offset):return dict(offset=offset,length=len(data),sha256=sha(data),base64=base64.b64encode(data).decode())
def resume(raw):
 mid=len(raw)//2;a,b=raw[:mid],raw[mid:];pre=dict(total_bytes=len(a),source_sha256=sha(a),chunks=[chunk(a,0)] if a else [])
 cp=actual(RES,dict(operation='checkpoint',prefix=pre))
 return dict(operation='resume',prefix=pre,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(b),suffix_sha256=sha(b),suffix_chunks=[chunk(b,mid)] if b else [])
def enc(docs):
 return b'\r\n'.join(canon(dict(doc=json.dumps(x,ensure_ascii=False,separators=(',',':')))) for x in docs)
def er(b,a,braw=None,araw=None,path=None,rr=None,oc=None):
 path=[{'key':'secret-items'}] if path is None else path;rr=rr or dict(min=1,max=1);oc=oc or dict(min=1,max=1)
 c=dict(before_resume=resume(enc(b) if braw is None else braw),after_resume=resume(enc(a) if araw is None else araw),document_field='doc',parent_path=path+[{'any_index':True}],child_contracts=[dict(key='a',allowed_kind='integer',required=True,nullable=False,cardinality=None)],witness_subset=dict(keys=['a'],mode='present'))
 ar=dict(before=b,after=a,parent_path=path,parent_kind='array',child_contracts=[],parent_cardinality=rr,co_occurrence=None)
 return dict(nested_request=c,nested_stdout_sha256=digest(C,c),collection_path=path,raw_cardinality=rr,object_cardinality=oc,array_context_stdout_sha256=digest(A,ar))
def side(q,label):return dict(request=q,stdout_sha256=digest(E,q),selected_side=label)

STATES=('met','not_met','withheld')
def pair(b,a,paths=None,ranges=None,braw=None,araw=None,policy='accepted_only'):
 paths=paths or [[{'key':'left'}],[{'key':'right'}]]
 ranges=ranges or [dict(min=1,max=1)]*2
 qs=[er(b,a,braw,araw,path,ranges[i],ranges[i]) for i,path in enumerate(paths)]
 return dict(left=dict(request=qs[0],stdout_sha256=digest(E,qs[0])),right=dict(request=qs[1],stdout_sha256=digest(E,qs[1])),rejected_policy=policy)
def reached(v,path):
 if not path:return [v]
 s=path[0]
 if 'key' in s:return reached(v[s['key']],path[1:]) if type(v) is dict and s['key'] in v else []
 cells=v if type(v) is list else []
 if 'index' in s:return reached(cells[s['index']],path[1:]) if s['index']<len(cells) else []
 return [u for x in cells for u in reached(x,path[1:])]
def status(d,p,rr,oc):
 a=[x for x in reached(d,p) if type(x) is list]
 if not a:return 'withheld'
 return 'met' if all(rr['min']<=len(z)<=rr['max'] and oc['min']<=sum(type(x) is dict for x in z)<=oc['max'] for z in a) else 'not_met'
def oracle(docs,q):
 m={x:{y:0 for y in STATES} for x in STATES}
 for d in docs:
  a,b=[status(d,r['request']['collection_path'],r['request']['raw_cardinality'],r['request']['object_cardinality']) for r in (q['left'],q['right'])]
  m[a][b]+=1
 return m
def sample():
 b=[{'left':[{}],'right':[{}]},{'left':[],'right':[]}];a=[{'left':[{}],'right':[]},{'left':[],'right':[{}]}];return b,a,pair(b,a)

from collections import Counter
BASE=ROOT/'portable_lattice/l16'
D=BASE/'physical-line-proof/physical_proof.py';EC=BASE/'byte-range-cover/byte_range_cover.py';H=BASE/'partition-seam-audit/partition_seam.py';J=BASE/'multi-window-seam-custody/window_custody.py';L=BASE/'window-evidence-quality-contract/window_quality.py'
def nactual(p,q):
 r=call(p,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout),sha(r.stdout)
def dig(v):return sha(canon(v))
def frame(n):return n.to_bytes(8,'big')
def hh(tag,*v):return hashlib.sha256(b'L16-PHYSICAL-LINE-v1\0'+tag+b'\0'+b''.join(v)).digest()
def proof(lines,selected):
 # Independent literal framing for known synthetic {} and [] physical rows.
 raw=b''.join(lines);m=[];offset=0;leaves=[]
 for i,b in enumerate(lines,1):
  accepted=b.startswith(b'{');z=dict(line=i,offset=offset,length=len(b),sha256=sha(b),status='accepted' if accepted else 'rejected',terminated_by_lf=b.endswith(b'\n'));reason=b'' if accepted else b'not_object'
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
  d=dict(physical_request=p,verification_receipt_sha256=dig(nactual(D,p)[0]),ranges=[r]);h=dict(expected_root=root,target=dict(start_offset=a,end_offset_exclusive=b),partitions=[dict(range=r,disclosure=dict(cover_request=d,cover_receipt_sha256=dig(nactual(EC,d)[0])))])
  ws.append(dict(seam_request=h,seam_receipt_sha256=dig(nactual(H,h)[0])))
 q=dict(expected_root=root,expected_range=dict(start_offset=expected[0],end_offset_exclusive=expected[1]),windows=ws);l=dict(window_request=q,window_receipt_sha256=dig(nactual(J,q)[0]),bands=bands)
 return dict(request=l,stdout_sha256=nactual(L,l)[1])

def envelope(docs,rejected=False):
 # Exact same physical lengths for accepted records, using outer JSON whitespace.
 v=[canon(dict(doc=json.dumps(x,separators=(',',':')))) for x in docs];n=max(map(len,v))
 rows=[x+b' '*(n-len(x))+b'\r\n' for x in v]
 if rejected:rows.append(b'[]\n')
 return rows
def star(lines,center,k=3):
 n=sum(map(len,lines));mid=len(lines[0]);bands=[band(0,n)]
 others=[i for i in range(1,5) if i!=center]
 return dict(minimum_view_count=k,views=[view(lines,[(0,mid,[center,i]),(mid,n,[center,i])],bands,(0,n)) for i in others])
def wrap(g,a,b):
 return dict(nested=dict(request=g,stdout_sha256=digest(G,g)),before=dict(request=a,stdout_sha256=digest(N,a)),after=dict(request=b,stdout_sha256=digest(N,b)))
def sample(strict=False):
 docs=[{'left':[{}],'right':[{}]},{'left':[0],'right':[{}]},{'left':[{}],'right':[0]},{'left':[0],'right':[0]}]
 lines=envelope(docs,strict);raw=b''.join(lines);g=pair(docs,docs,braw=raw,araw=raw,policy='strict_no_rejected' if strict else 'accepted_only')
 return docs,lines,wrap(g,star(lines,1),star(lines,2))
def partialsample():
 docs=[{'left':[{}],'right':[{}]},{'left':[0],'right':[{}]},{'left':[{}],'right':[0]},{'left':[0],'right':[0]}];lines=envelope(docs);raw=b''.join(lines);n=len(raw);width=len(lines[0]);bands=[band(0,n)]
 # First line qualified except final LF; three distinct views, shared clip partial.
 views=[view(lines,[(0,width-1,[1]),(width,n,[j])],bands,(0,n)) for j in (2,3,4)]
 a=dict(minimum_view_count=3,views=views);g=pair(docs,docs,braw=raw,araw=raw);return docs,lines,wrap(g,a,star(lines,1))
def splitviews():
 docs=[{'left':[{}],'right':[{}]},{'left':[0],'right':[{}]},{'left':[{}],'right':[0]},{'left':[0],'right':[0]}]
 lines=envelope(docs);raw=b''.join(lines);n=len(raw);mid=len(lines[0])//2;bands=[band(0,n)]
 views=[view(lines,[(0,mid,[1]),(mid,n,[2])],bands,(0,n)),view(lines,[(0,mid,[1]),(mid,n,[1])],bands,(0,n)),view(lines,[(0,mid,[2]),(mid,n,[1])],bands,(0,n))]
 a=dict(minimum_view_count=2,views=views);g=pair(docs,docs,braw=raw,araw=raw);return docs,lines,wrap(g,a,star(lines,1,2))
def boundary_four_views():
 # Four accepted physical lines, same length except truly unterminated final line.
 # Different explicit nested withheld states among full/partial own coordinates.
 docs=[{'left':[{}],'right':[{}]},{'right':[{}]},{'left':[0],'right':[{}]},{'left':[{}]}]
 lines=envelope(docs);lines[-1]=lines[-1][:-2];raw=b''.join(lines)
 a,b,c=len(lines[0]),sum(map(len,lines[:2])),sum(map(len,lines[:3]));n=len(raw);bands=[band(0,b),band(b,n)]
 blocks=[
  [(0,a,[1]),(a,b-1,[2]),(c,n,[4])],
  [(0,a,[1,3]),(a,b-1,[2]),(c,n,[4])],
  [(0,a,[1]),(a+1,b-1,[2]),(c+1,n,[4])],
  [(0,a,[3]),(a,b-1,[3]),(b,c,[3]),(c,n,[3])]
 ]
 views=[view(lines,x,bands,(0,n)) for x in blocks];v=dict(minimum_view_count=2,views=views)
 g=pair(docs,docs,braw=raw,araw=raw);return docs,lines,wrap(g,v,v)
def qualify(lines,n):
 k=n['minimum_view_count'];views=[]
 for v in n['views']:
  points=set()
  for w in v['request']['window_request']['windows']:
   for p in w['seam_request']['partitions']:
    if p['disclosure'] is None:continue
    r=p['range']
    for m in p['disclosure']['cover_request']['physical_request']['proof']['selected_lines']:
     points.update(range(max(r['start_offset'],m['offset']),min(r['end_offset_exclusive'],m['offset']+m['length'])))
  views.append(points)
 out=[];off=0
 for line in lines:
  positions=range(off,off+len(line));count=sum(sum(i in v for v in views)>=k for i in positions)
  out.append('full_k' if count==len(line) else 'partial_k' if count else 'none_k');off+=len(line)
 return out
class Tests(unittest.TestCase):
 def good(self,docs,lines,q):
  r=actual(ENTRY,q)
  for label in ('before','after'):
   x=r['sides'][label];g=q['nested']['request'];cats=qualify(lines,q[label]['request']);expected={k:{a:{b:0 for b in STATES} for a in STATES} for k in ('full_k','partial_k','none_k')}
   for d,c in zip(docs,cats):
    a,b=[status(d,g[z]['request']['collection_path'],g[z]['request']['raw_cardinality'],g[z]['request']['object_cardinality']) for z in ('left','right')]
    expected[c][a][b]+=1
   self.assertEqual(x['accepted_joint_by_custody'],expected);self.assertEqual(x['physical_lines'],len(lines));self.assertEqual(x['accepted_documents'],len(docs))
  return r
 def test_equal_marginals_different_co_met(self):
  d,l,q=sample();r=self.good(d,l,q);self.assertEqual(r['sides']['before']['full_k_both_met'],1);self.assertEqual(r['sides']['after']['full_k_both_met'],0)
  a,b=[actual(N,q[k]['request'])['global_summary'] for k in ('before','after')];self.assertEqual(a,b)
  g=actual(G,q['nested']['request']);self.assertEqual(g['sides']['before']['joint_counts'],g['sides']['after']['joint_counts'])
 def test_partial_crlf(self):
  d,l,q=partialsample();r=self.good(d,l,q);self.assertEqual(r['sides']['before']['accepted_joint_by_custody']['partial_k']['met']['met'],1);self.assertIsNone(r['sides']['before']['full_k_both_met_fraction'])
 def test_strict_rejected(self):
  d,l,q=sample(True);r=self.good(d,l,q);self.assertEqual(r['sides']['before']['rejected_lines'],1);self.assertIsNone(r['sides']['before']['full_k_both_met_fraction'])
 def test_wrong_source(self):
  d,l,q=sample();other=list(l);other[0]=other[0].replace(b'left',b'lefx',1);self.assertEqual(len(other[0]),len(l[0]));self.assertNotEqual(other[0],l[0]);n=star(other,1);x=copy.deepcopy(q);x['before']=dict(request=n,stdout_sha256=digest(N,n));r=call(ENTRY,x);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_coordinate_threshold_not_whole_views(self):
  d,l,q=splitviews();r=self.good(d,l,q);b=r['sides']['before'];self.assertEqual(b['full_k_both_met'],1);self.assertIn(dict(custody='full_k',whole_view_count=1,physical_lines=1),b['whole_line_view_count_histogram'])
 def test_four_views_final_unterminated_withheld(self):
  d,l,q=boundary_four_views();self.assertFalse(l[-1].endswith(b'\n'));self.assertTrue(all(x.endswith(b'\r\n') for x in l[:-1]))
  self.assertEqual(qualify(l,q['before']['request']),['full_k','partial_k','none_k','full_k'])
  r=self.good(d,l,q)
  for side in ('before','after'):
   v=r['sides'][side];m=v['accepted_joint_by_custody']
   self.assertEqual(m['full_k']['met']['met'],1);self.assertEqual(m['full_k']['met']['withheld'],1);self.assertEqual(m['partial_k']['withheld']['met'],1);self.assertEqual(m['none_k']['not_met']['met'],1)
   self.assertEqual(v['full_k_both_observed'],1);self.assertEqual(v['full_k_both_met_fraction'],{'numerator':1,'denominator':1})
   self.assertEqual((v['verified_at_least_k_bytes'],v['known_below_k_bytes'],v['never_verified_bytes']),(len(l[0])+len(l[1])-1+len(l[3]),len(l[2]),1))
   self.assertEqual(v['physical_lines'],4)
  n=actual(N,q['before']['request']);self.assertEqual((n['view_count'],n['band_count']),(4,2))
  proof=q['before']['request']['views'][0]['request']['window_request']['windows'][-1]['seam_request']['partitions'][0]['disclosure']['cover_request']['physical_request']['proof']
  self.assertEqual(proof['selected_lines'][-1]['line'],4);self.assertIs(proof['selected_lines'][-1]['terminated_by_lf'],False);self.assertEqual(proof['source_sha256'],sha(b''.join(l)))
 def test_all_pins_pre_activation(self):
  d,l,q=sample();pins=json.loads((P/'SOURCE_PINS.json').read_text())
  with tempfile.TemporaryDirectory() as tmp:
   t=Path(tmp);marker=t/'marker'
   for rel in [z['path'] for z in pins]+[str(ENTRY.relative_to(ROOT))]:
    f=t/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((ROOT/rel).read_bytes())
   for pin in pins:
    f=t/pin['path'];original=f.read_bytes();f.write_text(f'from pathlib import Path\nPath({str(marker)!r}).touch()\n');r=call(t/ENTRY.relative_to(ROOT),q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());f.write_bytes(original)
 def test_stale_receipt(self):
  d,l,q=sample();q['after']['stdout_sha256']='0'*64;r=call(ENTRY,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main()
