import base64,hashlib,json,random,subprocess,sys,unittest,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[2]
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q):return subprocess.run([sys.executable,"-I","-B",str(path)],input=canon(q),capture_output=True,timeout=180)
def invoke(path,q):
 r=call(path,q);assert r.returncode==0,r.stderr;return json.loads(r.stdout)
def chunk(b,o):return dict(offset=o,length=len(b),sha256=sha(b),base64=base64.b64encode(b).decode())
def resume(raw):
 n=len(raw)//2;a,b=raw[:n],raw[n:];pre=dict(total_bytes=len(a),source_sha256=sha(a),chunks=[chunk(a,0)] if a else [])
 cp=invoke(ROOT/"portable_lattice/l16/stream-resume/stream_resume.py",dict(operation="checkpoint",prefix=pre))
 return dict(operation="resume",prefix=pre,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(b),suffix_sha256=sha(b),suffix_chunks=[chunk(b,n)] if b else [])
def enc(v,ending=b"\n"):return canon(dict(doc=canon(v).decode()))+ending
def criterion(key,child="x",mode="present",extra=None):
 return dict(parent_path=[dict(key=key)]+(extra or []),child_contracts=[dict(key=child,allowed_kind="integer",required=True,nullable=False,cardinality=None)],witness_subset=dict(keys=[child],mode=mode))
def bind(before,after,a=None,b=None):
 a=a or criterion("a");b=b or criterion("b")
 common=dict(before_resume=resume(before),after_resume=resume(after),document_field="doc")
 x=invoke(P.parent/"source-bound-joint/source_bound.py",dict(**common,**a));y=invoke(P.parent/"source-bound-joint/source_bound.py",dict(**common,**b))
 return dict(**common,left_criterion=a,right_criterion=b,left_receipt_sha256=sha(canon(x)),right_receipt_sha256=sha(canon(y)))
def parents(d,path):
 if not path:return [d] if isinstance(d,dict) else []
 q,*rest=path
 if "key" in q:return parents(d[q["key"]],rest) if isinstance(d,dict) and q["key"] in d else []
 if not isinstance(d,list):return []
 if "index" in q:return parents(d[q["index"]],rest) if q["index"]<len(d) else []
 return [p for v in d for p in parents(v,rest)]
def support(d,c):
 p=parents(d,c["parent_path"]);key=c["witness_subset"]["keys"][0];m=c["witness_subset"]["mode"]
 if m=="present":q=any(key in x for x in p)
 elif m=="nonnull":q=any(x.get(key) is not None for x in p)
 else:q=any(type(x.get(key)) is int for x in p)
 return bool(p),q
class Test(unittest.TestCase):
 def check(self,r,before,after):
  p=call(P/"cross_parent_support.py",r);self.assertEqual(p.returncode,0,p.stderr);o=json.loads(p.stdout)
  for name,docs in [("before",before),("after",after)]:
   l=[support(d,r["left_criterion"]) for d in docs];rr=[support(d,r["right_criterion"]) for d in docs];x=o["sides"][name];self.assertEqual(x["accepted_documents"],len(docs))
   both=sum(a[1] and b[1] for a,b in zip(l,rr));le=sum(a[1] for a in l);ri=sum(a[1] for a in rr);elig=sum(a[0] and b[0] for a,b in zip(l,rr))
   self.assertEqual(x["all_accepted"]["left"],le);self.assertEqual(x["all_accepted"]["right"],ri);self.assertEqual(x["all_accepted"]["both"],both);self.assertEqual(x["all_accepted"]["neither"],len(docs)-(le+ri-both));self.assertEqual(x["both_eligible"]["denominator"],elig)
   self.assertEqual(x["both_eligible"]["both"],both);self.assertEqual(x["both_eligible"]["both_rate"] is None,elig==0)
  return o
 def test_equal_marginals_different_intersection(self):
  b=[dict(a={"x":1},b={"x":2}),dict(a={},b={})];a=[dict(a={"x":1},b={}),dict(a={},b={"x":2})]
  r=bind(enc(b[0],b"\r\n")+b"\n"+enc(b[1],b""),enc(a[0])+b'{"doc":{}}\n'+enc(a[1],b""));x=self.check(r,b,a)
  self.assertEqual(x["delta"]["both"],-1);self.assertEqual(x["delta"]["left"],0);self.assertEqual(x["delta"]["right"],0)
 def test_all_rejected_no_denominator(self):
  r=bind(b'{"doc":{}}\n\xff\n\n',b"");self.check(r,[],[])
 def test_different_parent_occurrences(self):
  d=[dict(a=[{},{"x":1},{"x":2}],b=[{"x":3},{}])]
  r=bind(enc(d[0]),enc(d[0]),criterion("a",extra=[dict(any_index=True)]),criterion("b",extra=[dict(any_index=True)]));self.check(r,d,d)
 def test_zero_both_eligible(self):
  d=[dict(a={"x":1}),dict(b={"x":2})];self.check(bind(b"".join(enc(x) for x in d),b""),d,[])
 def test_typed_key_and_index(self):
  d=[{"0":{"x":1},"a":[{"x":2}]}]
  self.check(bind(enc(d[0]),b"",criterion("0"),criterion("a",extra=[dict(index=0)])),d,[])
 def test_complete_beyond_capped_witnesses(self):
  d=[dict(a={"x":i,"private":"SECRET_SYNTH_"+str(i)},b={"x":i}) for i in range(12)]
  r=bind(b"".join(enc(x) for x in d),b"");x=self.check(r,d,[]);self.assertEqual(x["sides"]["before"]["all_accepted"]["both"],12);q=call(P/"cross_parent_support.py",r);self.assertNotIn(b"SECRET_SYNTH",q.stdout);self.assertNotIn(b"physical_line_sha256",q.stdout);self.assertNotIn(b"accepted_document_ordinal",q.stdout)
 def test_receipt_and_equal_path_refusal(self):
  r=bind(enc(dict(a={"x":1},b={"x":1})),b"")
  for k,v in [("left_receipt_sha256","0"*64),("right_receipt_sha256","0"*64),("right_criterion",r["left_criterion"])]:
   p=call(P/"cross_parent_support.py",{**r,k:v});self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
 def test_tamper_refused_before_any_activation(self):
  r=bind(enc(dict(a={"x":1},b={"x":2})),b"")
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);shutil.copytree(ROOT/"portable_lattice",root/"portable_lattice")
   entry=root/"portable_lattice/l15/cross-parent-document-support/cross_parent_support.py"
   target=root/"portable_lattice/l15/source-bound-joint/source_bound.py";marker=root/"marker"
   target.write_bytes(target.read_bytes()+("\nfrom pathlib import Path; Path("+repr(str(marker))+").touch()\n").encode())
   q=call(entry,r);self.assertEqual(q.returncode,2);self.assertEqual(json.loads(q.stderr)["error"],"DEPENDENCY_MISMATCH");self.assertFalse(marker.exists())
 def test_checkpoint_refusal(self):
  r=bind(enc(dict(a={"x":1},b={"x":2})),b"")
  r["before_resume"]["checkpoint"]["pending_bytes"]+=1
  q=call(P/"cross_parent_support.py",r);self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
 def test_seeded_oracle(self):
  rng=random.Random(84)
  for _ in range(8):
   d=[{g:{k:rng.choice([None,1,False,1.0]) for k in ["x"] if rng.randrange(2)} for g in ["a","b"] if rng.randrange(3)} for _ in range(rng.randrange(1,5))]
   r=bind(b"\n"+b"".join(enc(x,b"\r\n") for x in d),b"",criterion("a",mode=rng.choice(["present","nonnull","conform"])),criterion("b",mode=rng.choice(["present","nonnull","conform"])));self.check(r,d,[])
if __name__=="__main__":unittest.main()
