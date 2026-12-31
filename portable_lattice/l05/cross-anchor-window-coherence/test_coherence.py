import base64,copy,hashlib,json,struct,subprocess,sys,unittest,random
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q),capture_output=True,cwd=ROOT,timeout=60)
def invoke(path,q):
 p=call(ROOT/path,q);assert p.returncode==0,p.stderr;return p.stdout
A='portable_lattice/l05/payload-chain/payload_chain.py';C='portable_lattice/l05/segment-custody/segment_custody.py'
ENTITY='synthetic-雪'
def rows(raws,anchor,start,revision_prefix='r',explicit_rids=None):
 out=[];prev=anchor
 for n,data in enumerate(raws,start+1):
  rid=explicit_rids[n-start-1] if explicit_rids is not None else revision_prefix+str(n);h=sha(data)
  def frame(b):return len(b).to_bytes(4,'big')+b
  d=sha(b'pocket.lattice.l05.payload-chain.v1\0'+frame(ENTITY.encode())+n.to_bytes(8,'big')+frame(rid.encode())+len(data).to_bytes(8,'big')+bytes.fromhex(h)+bytes.fromhex(prev))
  out.append(dict(sequence=n,revision_id=rid,payload_base64=base64.b64encode(data).decode(),payload_sha256=h,previous_entry_sha256=prev,entry_sha256=d));prev=d
 return out
def window(anchor,start,entries,overlap=False):
 a=dict(sequence=start,entry_sha256=anchor);end=start+len(entries);segments=[]
 def segment(i,es,anchor):
  q=dict(entity_id=ENTITY,anchor=anchor,expected_end=es[-1]['sequence'],entries=es)
  return dict(segment_id=i,chain=q,receipt_sha256=sha(invoke(A,q).rstrip(b'\n')))
 if entries:
  segments=[segment('first',entries,a)]
  if overlap:segments.append(segment('duplicate',entries,a))
 return dict(entity_id=ENTITY,anchor=a,expected_end=end,segments=segments)
def bind(left,right):
 return dict(left_request=left,right_request=right,left_expected_anchor=left['anchor'],right_expected_anchor=right['anchor'],
             left_stdout_sha256=sha(invoke(C,left)),right_stdout_sha256=sha(invoke(C,right)))
def example():return json.loads((P/'example.json').read_bytes())
def pair(raws,at=2,alt=None,rev='r',extra=None,duplicate=False):
 a='a'*64;r=rows(raws,a,0);pin=r[at-1]['entry_sha256']
 suffix=raws[at:]+(extra or [])
 right=rows(suffix,alt or pin,at,rev)
 return bind(window(a,0,r,duplicate),window(alt or pin,at,right,duplicate))
class Tests(unittest.TestCase):
 def good(self,q):
  p=call(P/'coherence.py',q);self.assertEqual((p.returncode,p.stderr),(0,b''));return json.loads(p.stdout)
 def refuse(self,q):
  p=call(P/'coherence.py',q);self.assertEqual((p.returncode,p.stdout),(2,b''))
 def test_linked_overlap_extension(self):
  q=example();r=self.good(q);self.assertEqual(r['classification'],'linked_overlap');self.assertEqual(r['overlap']['coordinate_count'],1);self.assertEqual(r['overlap']['equal_entry_count'],1);self.assertEqual(r['geometry'],'later_extends')
 def test_anchor_mismatch_same_payload(self):
  r=self.good(pair([b'a',b'b',b'c'],alt='b'*64));self.assertEqual(r['classification'],'anchor_mismatch');self.assertEqual(r['overlap']['equal_payload_count'],1);self.assertEqual(r['overlap']['equal_entry_count'],0)
 def test_linked_anchor_suffix_divergence(self):
  r=self.good(pair([b'a',b'b',b'c'],rev='different-'));self.assertEqual(r['classification'],'overlap_divergence');self.assertEqual(r['overlap']['equal_payload_count'],1);self.assertEqual(r['overlap']['equal_entry_count'],0)
 def test_adjacent(self):
  r=self.good(pair([b'a',b'b'],extra=[b'c']));self.assertEqual(r['classification'],'linked_adjacency');self.assertEqual(r['overlap']['coordinate_count'],0)
 def test_gap(self):
  r=rows([b'a'], 'a'*64,0);later=rows([b'a'],'b'*64,5)
  o=self.good(bind(window('a'*64,0,r),window('b'*64,5,later)));self.assertEqual(o['classification'],'gap_unverified');self.assertIsNone(o['later_anchor_matches_earlier'])
 def test_contained_and_reversal(self):
  a='a'*64;r=rows([b'a',b'b',b'c',b'd'],a,0);q=bind(window(a,0,r),window(r[0]['entry_sha256'],1,r[1:3]))
  x=self.good(q);self.assertEqual(x['geometry'],'later_contained');rev=bind(q['right_request'],q['left_request']);y=self.good(rev)
  for k in ('classification','geometry','overlap','later_anchor_matches_earlier'):self.assertEqual(x[k],y[k])
 def test_empty_later(self):
  a='a'*64;r=rows([b'a',b'b'],a,0);pin=r[0]['entry_sha256'];o=self.good(bind(window(a,0,r),window(pin,1,[])));self.assertEqual(o['classification'],'linked_anchor_only')
 def test_incomplete(self):
  q=example();q['right_request']['segments']=[];q['right_stdout_sha256']=sha(invoke(C,q['right_request']));self.refuse(q)
 def test_anchor_receipt_equal_coordinate(self):
  for k in ('left_stdout_sha256','right_stdout_sha256'):
   q=example();q[k]='0'*64;self.refuse(q)
  q=example();q['right_expected_anchor']=q['left_expected_anchor'];self.refuse(q)
  q=example();self.refuse(bind(q['left_request'],q['left_request']))
 def test_duplicate_copy(self):
  o=self.good(pair([b'a',b'b',b'c'],duplicate=True));self.assertEqual(o['overlap']['equal_entry_count'],1)
 def test_seeded_direct(self):
  rng=random.Random(56)
  for _ in range(5):
   n=rng.randrange(3,8);raw=[rng.randbytes(3) for _ in range(n)];at=rng.randrange(1,n);alt=rng.choice([None,'f'*64])
   o=self.good(pair(raw,at=at,alt=alt));self.assertEqual(o['overlap']['coordinate_count'],n-at);self.assertEqual(o['overlap']['equal_payload_count'],n-at);self.assertEqual(o['overlap']['equal_entry_count'],n-at if alt is None else 0)
 def test_cross_window_revision_conflict(self):
  a='a'*64;r=rows([b'a',b'b'],a,0);pin=r[-1]['entry_sha256']
  later=rows([b'c'],pin,2,explicit_rids=['r1'])
  o=self.good(bind(window(a,0,r),window(pin,2,later)))
  self.assertEqual(o['classification'],'cross_window_revision_conflict');self.assertTrue(o['later_anchor_matches_earlier']);self.assertEqual(o['cross_window_revision_conflict_count'],1)
 def test_sparse_max_sequence(self):
  n=(1<<53)-2;r=rows([b'z'],'b'*64,n)
  o=self.good(bind(window('a'*64,0,[]),window('b'*64,n,r)));self.assertEqual(o['classification'],'gap_unverified');self.assertEqual(o['unverified_gap_coordinate_count'],n)
 def test_payload_difference(self):
  a='a'*64;r=rows([b'a',b'b',b'c'],a,0);pin=r[0]['entry_sha256'];later=rows([b'b',b'x'],pin,1)
  o=self.good(bind(window(a,0,r),window(pin,1,later)));self.assertEqual(o['overlap']['first_payload_difference_sequence'],3);self.assertEqual(o['overlap']['first_entry_difference']['sequence'],3)
 def test_no_raw_echo(self):
  q=pair([b'synthetic private payload',b'c',b'd']);p=call(P/'coherence.py',q);self.assertEqual(p.returncode,0);self.assertNotIn(b'synthetic',p.stdout);self.assertNotIn(b'payload_base64',p.stdout)
if __name__=='__main__':unittest.main(verbosity=2)
