import base64,copy,hashlib,json,random,subprocess,sys,tempfile,shutil,unittest
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parent/'detached-payload-membership'/'verify_witness.py';J=P/'window_coherence.py'
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def cli(path,q,ok=True):
 r=subprocess.run([sys.executable,'-I','-B',str(path)],input=q if isinstance(q,bytes) else canon(q),capture_output=True,timeout=60)
 if ok:assert r.returncode==0,r.stderr;return json.loads(r.stdout),r.stdout
 assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
def frame(e,n,r,b,p):
 f=lambda s:len(s.encode()).to_bytes(4,'big')+s.encode()
 return sha(b'pocket.lattice.l05.payload-chain.v1\0'+f(e)+n.to_bytes(8,'big')+f(r)+len(b).to_bytes(8,'big')+hashlib.sha256(b).digest()+bytes.fromhex(p))
def full(n=8,entity='synthetic'):
 an={'sequence':0,'entry_sha256':'1'*64};rows=[];vals={};prev=an['entry_sha256']
 for i in range(1,n+1):
  b=('synthetic-'+str(i)).encode();vals[i]=b;r='r'+str(i);h=frame(entity,i,r,b,prev)
  rows.append(dict(sequence=i,revision_id=r,payload_length=len(b),payload_sha256=sha(b),previous_entry_sha256=prev,entry_sha256=h));prev=h
 return an,rows,vals
def window(full,lo,hi,selected,entity='synthetic',alter_anchor=None,alter_row=None):
 aa,rr,vals=full;an=dict(sequence=lo,entry_sha256=alter_anchor or (rr[lo-1]['entry_sha256'] if lo else aa['entry_sha256']));rows=[];prev=an['entry_sha256'];selected=sorted(selected);data=[]
 for i in range(lo+1,hi+1):
  b=vals[i];r=rr[i-1]['revision_id']
  if alter_row and i==alter_row:r+='-other'
  h=frame(entity,i,r,b,prev);rows.append(dict(sequence=i,revision_id=r,payload_length=len(b),payload_sha256=sha(b),previous_entry_sha256=prev,entry_sha256=h));prev=h
  if i in selected:data.append(dict(sequence=i,payload_base64=base64.b64encode(b).decode()))
 tip=dict(sequence=hi,entry_sha256=prev)
 w=dict(schema='pocket.lattice.l05.detached_payload_witness.v1',entity_id=entity,anchor=an,tip=tip,custody_stdout_sha256='2'*64,selected_sequences=selected,entries=rows)
 return dict(witness=w,expected_witness_sha256=sha(canon(w)),expected_anchor=an,expected_tip=tip,expected_selected_sequences=selected,selected_payloads=data)
def bind(a,b):
 return dict(earlier_request=a,earlier_stdout_sha256=sha(cli(G,a)[1]),later_request=b,later_stdout_sha256=sha(cli(G,b)[1]))
def oracle(q,y):
 a,b=q['earlier_request'],q['later_request'];aw={r['sequence']:r for r in a['witness']['entries']};bw={r['sequence']:r for r in b['witness']['entries']}
 sa={x['sequence']:base64.b64decode(x['payload_base64']) for x in a['selected_payloads']};sb={x['sequence']:base64.b64decode(x['payload_base64']) for x in b['selected_payloads']}
 overlap=set(aw)&set(bw);both=set(sa)&set(sb)
 assert y['overlap_metadata_coordinate_count']==len(overlap)
 assert y['overlap_exact_metadata_count']==sum(aw[i]==bw[i] for i in overlap)
 assert y['overlap_same_payload_commitment_count']==sum((aw[i]['payload_length'],aw[i]['payload_sha256'])==(bw[i]['payload_length'],bw[i]['payload_sha256']) for i in overlap)
 assert y['common_selected_count']==len(both) and y['common_selected_equal_bytes_count']==sum(sa[i]==sb[i] for i in both)
 assert y['overlap_selected_membership_counts']==dict(both=len(both),earlier_only=len((set(sa)&overlap)-set(sb)),later_only=len((set(sb)&overlap)-set(sa)),neither=len(overlap-set(sa)-set(sb)))
class Tests(unittest.TestCase):
 def test_overlap_selection_distinct(self):
  x=full();a=window(x,0,5,[2,3])
  for sel,n in [([3,6],1),([4,6],0)]:
   q=bind(a,window(x,2,6,sel));y,_=cli(J,q);oracle(q,y);self.assertEqual(y['metadata_window_status'],'linked_overlap');self.assertEqual(y['common_selected_count'],n)
 def test_adjacent_gap_and_anchor(self):
  x=full();a=window(x,0,3,[2])
  for b,status in [(window(x,3,6,[4]),'linked_adjacent'),(window(x,4,6,[5]),'disjoint_gap_withheld'),(window(x,3,6,[4],alter_anchor='9'*64),'anchor_mismatch')]:
   q=bind(a,b);y,_=cli(J,q);oracle(q,y);self.assertEqual(y['metadata_window_status'],status);self.assertEqual(y['common_selected_count'],0)
 def test_divergent_overlap_same_payload(self):
  x=full();q=bind(window(x,0,5,[3,4]),window(x,2,6,[3,4],alter_row=3))
  y,_=cli(J,q);oracle(q,y);self.assertEqual(y['metadata_window_status'],'linked_anchor_metadata_divergence');self.assertEqual(y['common_selected_equal_bytes_count'],2);self.assertEqual(y['overlap_exact_metadata_count'],0)
 def test_different_selected_payload(self):
  x=full();other=copy.deepcopy(x);other[2][3]=b'different synthetic bytes'
  q=bind(window(x,0,5,[3,4]),window(other,2,6,[3,4]));y,_=cli(J,q);oracle(q,y);self.assertEqual(y['metadata_window_status'],'linked_anchor_metadata_divergence');self.assertEqual(y['common_selected_different_bytes_count'],1);self.assertEqual(y['common_selected_equal_bytes_count'],1)
 def test_seeded(self):
  rng=random.Random(505)
  for _ in range(16):
   x=full();lo=rng.randrange(0,3);aend=rng.randrange(lo+1,7);blo=rng.randrange(lo+1,7);bend=rng.randrange(blo+1,9)
   sa=rng.sample(range(lo+1,aend+1),rng.randint(1,aend-lo));sb=rng.sample(range(blo+1,bend+1),rng.randint(1,bend-blo));q=bind(window(x,lo,aend,sa),window(x,blo,bend,sb));y,_=cli(J,q);oracle(q,y)
 def test_refusals(self):
  x=full();q=bind(window(x,0,3,[2]),window(x,2,4,[3]))
  for f in [lambda x:x.update(earlier_stdout_sha256='0'*64),lambda x:x.update(later_stdout_sha256='0'*64),lambda x:x.update(extra=True),lambda x:x['later_request'].update(expected_tip={'sequence':4,'entry_sha256':'0'*64})]:
   z=copy.deepcopy(q);f(z);cli(J,z,False)
  cli(J,bind(window(x,0,3,[2]),window(x,0,4,[3])),False)
  cli(J,bind(window(x,0,3,[2]),window(x,2,4,[3],entity='other')),False)
  for raw in [b'{"a":1,"a":2}',b'\xff',b'{"a":-0}']:cli(J,raw,False)
 def test_max_rows(self):
  x=full(2050);q=bind(window(x,0,2048,list(range(1,65))),window(x,2,2050,list(range(3,67))))
  y,_=cli(J,q);oracle(q,y);self.assertEqual(y['overlap_metadata_coordinate_count'],2046);self.assertEqual(y['common_selected_count'],62)
 def test_dependency(self):
  x=full();q=bind(window(x,0,3,[2]),window(x,2,5,[3]));expected,_=cli(J,q)
  with tempfile.TemporaryDirectory() as td:
   d=Path(td)/'portable_lattice'/'l05';shutil.copytree(P.parent,d);marker=Path(td)/'marker';target=d/P.name/J.name
   self.assertEqual(cli(target,q)[0],expected)
   for name in ('membership_core.py','verify_witness.py'):
    p=d/'detached-payload-membership'/name;b=p.read_bytes()
    p.write_bytes(("open("+repr(str(marker))+").close()\n").encode()+b)
    r=subprocess.run([sys.executable,'-I','-B',str(target)],input=canon(q),capture_output=True,timeout=60)
    self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
    self.assertFalse(marker.exists());p.write_bytes(b);self.assertEqual(cli(target,q)[0],expected)
if __name__=='__main__':unittest.main()
