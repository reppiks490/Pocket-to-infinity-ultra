import base64,copy,hashlib,json,os,struct,subprocess,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q),capture_output=True,timeout=30,cwd=ROOT)
def producer(path,q):
 p=call(ROOT/path,q);assert p.returncode==0,p.stderr;return p.stdout
def chain(raws,anchor='a'*64,start=0):
 entity='synthetic-雪'; rows=[];prev=anchor
 def frame(b):return struct.pack('>I',len(b))+b
 for i,raw in enumerate(raws,start+1):
  rid='r'+str(i);h=sha(raw)
  entry=sha(b'pocket.lattice.l05.payload-chain.v1\0'+frame(entity.encode())+struct.pack('>Q',i)+frame(rid.encode())+struct.pack('>Q',len(raw))+bytes.fromhex(h)+bytes.fromhex(prev))
  rows.append(dict(sequence=i,revision_id=rid,payload_base64=base64.b64encode(raw).decode(),payload_sha256=h,previous_entry_sha256=prev,entry_sha256=entry));prev=entry
 a=dict(sequence=start,entry_sha256=anchor)
 r=dict(entity_id=entity,anchor=a,expected_end=start+len(raws),entries=rows)
 ar=producer('portable_lattice/l05/payload-chain/payload_chain.py',r)
 return dict(entity_id=entity,anchor=a,expected_end=start+len(raws),segments=[dict(segment_id='one',chain=r,receipt_sha256=sha(ar.rstrip(b'\n')))])
def example():
 q=json.loads((HERE/'example.json').read_bytes());return q
def bind(q):return call(HERE/'binding.py',q)
def repin_c(q):
 q['custody_stdout_sha256']=sha(producer('portable_lattice/l05/segment-custody/segment_custody.py',q['custody_request']))
class Binding(unittest.TestCase):
 def positive(self,q):
  p=bind(q);self.assertEqual((p.returncode,p.stderr),(0,b''));return json.loads(p.stdout)
 def refuse(self,q):
  p=bind(q);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"INVALID_PHYSICAL_CHAIN_BINDING"}\n'))
 def test_exact_selected(self):
  q=example();r=self.positive(q)
  self.assertEqual(r['selected_count'],4);self.assertEqual(r['selected_accepted'],3);self.assertEqual(r['selected_rejected'],1)
  self.assertEqual(r['selected_byte_count'],21);self.assertFalse(r['whole_source_verified'])
  for w,m in zip(q['physical_request']['selected_raw_lines'],r['bindings']):
   raw=base64.b64decode(w['base64']);self.assertEqual(m['line'],w['line']);self.assertEqual(m['sha256'],sha(raw))
 def test_lf_crlf(self):
  q=example();raws=[base64.b64decode(x['base64']) for x in q['physical_request']['selected_raw_lines']];raws[0]=raws[0].replace(b'\r\n',b'\n')
  q['custody_request']=chain(raws);repin_c(q);self.refuse(q)
 def test_wrong_sequence(self):
  q=example();q['mapping'][0]['sequence'],q['mapping'][2]['sequence']=q['mapping'][2]['sequence'],q['mapping'][0]['sequence'];self.refuse(q)
 def test_wrong_ordinal(self):
  q=example();q['physical_request']['selected_raw_lines'][2]['line']=5;self.refuse(q)
 def test_missing_duplicate_mapping(self):
  for edit in (lambda x:x.pop(),lambda x:x.append(x[0]),lambda x:x[1].update(sequence=x[0]['sequence']),lambda x:x[0].update(line=5)):
   q=example();edit(q['mapping']);self.refuse(q)
 def test_stale_receipt(self):
  for k in ('physical_stdout_sha256','custody_stdout_sha256'):
   q=example();q[k]='0'*64;self.refuse(q)
 def test_alternate_anchor(self):
  q=example();raws=[base64.b64decode(x['base64']) for x in q['physical_request']['selected_raw_lines']]
  q['custody_request']=chain(raws,'b'*64);repin_c(q);self.refuse(q)
 def test_incomplete(self):
  q=example();q['custody_request']['segments']=[];repin_c(q);self.refuse(q)
 def test_no_prove_operation(self):
  q=example();q['physical_request']['operation']='prove';self.refuse(q)
 def test_unordered_mapping(self):
  q=example();a=self.positive(q);q['mapping'].reverse();b=self.positive(q);self.assertEqual(a['bindings'],b['bindings'])
 def test_proof_frontier_tamper(self):
  q=example();q['physical_request']['proof']['siblings'][0]['sha256']='0'*64;self.refuse(q)
 def test_bad_mapping_lexical_types(self):
  for v in (True,0,-1,9007199254740992):
   q=example();q['mapping'][0]['line']=v;self.refuse(q)
 def test_duplicate_json_and_nonfinite(self):
  for raw in (b'{"mapping":[],"mapping":[]}',b'{"mapping":NaN}',b'{"mapping":1.0}'):
   p=subprocess.run([sys.executable,'-I','-B',str(HERE/'binding.py')],input=raw,capture_output=True)
   self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"INVALID_PHYSICAL_CHAIN_BINDING"}\n'))
 def test_no_raw_echo(self):
  q=example();p=bind(q);self.assertEqual(p.returncode,0)
  for s in q['physical_request']['selected_raw_lines']:self.assertNotIn(s['base64'].encode(),p.stdout)
  self.assertNotIn(b'synthetic-',p.stdout)
if __name__=='__main__':unittest.main(verbosity=2)
