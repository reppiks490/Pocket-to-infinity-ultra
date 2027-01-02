"""Direct physical line/typed parent witness count oracle and actual producer checkpoints."""
from pathlib import Path
import base64,hashlib,itertools,json,random,subprocess,sys,unittest,copy,tempfile,shutil
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'proof_support.py';RESUME=ROOT/'portable_lattice/l16/stream-resume/stream_resume.py'
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=60)
def invoke(path,q):
    r=call(path,q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout)
def chunk(data,offset):return dict(offset=offset,length=len(data),sha256=sha(data),base64=base64.b64encode(data).decode())
def resume(raw,seam):
    a,b=raw[:seam],raw[seam:];pre=dict(total_bytes=len(a),source_sha256=sha(a),chunks=[chunk(a,0)] if a else [])
    cp=invoke(RESUME,dict(operation='checkpoint',prefix=pre))
    return dict(operation='resume',prefix=pre,checkpoint=cp,total_bytes=len(raw),source_sha256=sha(raw),suffix_bytes=len(b),suffix_sha256=sha(b),suffix_chunks=[chunk(b,seam)] if b else [])
def enc(v,ending=b'\n'):return json.dumps({'doc':json.dumps(v,ensure_ascii=False,separators=(',',':'))},ensure_ascii=False,separators=(',',':')).encode()+ending
def contract(k,required=True,nullable=False,kind='integer',cardinality=None):return dict(key=k,allowed_kind=kind,required=required,nullable=nullable,cardinality=cardinality)
def make(raw1,raw2,cs=None,path=None,keys=None,mode='present',seam1=None,seam2=None):
    b=resume(raw1,len(raw1)//2 if seam1 is None else seam1);a=resume(raw2,len(raw2)//2 if seam2 is None else seam2)
    return dict(before_resume=b,after_resume=a,document_field='doc',parent_path=[{'key':'rows'},{'any_index':True}] if path is None else path,child_contracts=[contract(k) for k in 'abc'] if cs is None else cs,witness_subset=dict(keys=list('abc') if keys is None else keys,mode=mode))
def result(q):return invoke(CLI,q)
def physical(raw):
    parts=raw.split(b'\n');return [p+b'\n' for p in parts[:-1]]+([parts[-1]] if parts[-1] else [])
def parents(v,path):
    if not path:return [v] if type(v) is dict else []
    s=path[0]
    if 'key' in s:return parents(v[s['key']],path[1:]) if type(v) is dict and s['key'] in v else []
    if type(v) is not list:return []
    if 'index' in s:return parents(v[s['index']],path[1:]) if s['index']<len(v) else []
    return [p for child in v for p in parents(child,path[1:])]
def condition(p,c,m):
    k=c['key']
    if m=='present':return k in p
    if m=='nonnull':return k in p and p[k] is not None
    if k not in p:return not c['required']
    v=p[k]
    if v is None:return c['nullable']
    kind={'integer':int,'boolean':bool,'real':float,'string':str,'object':dict,'array':list}[c['allowed_kind']]
    return type(v) is kind and (c['cardinality'] is None or c['cardinality']['min']<=len(v)<=c['cardinality']['max'])
def merkle(raw,classes):
    # Independent literal binary hash grammar and physical slice handling.
    def u(n):return n.to_bytes(8,'big')
    def frame(x):return u(len(x))+x
    def h(tag,*xs):return hashlib.sha256(b'L16-PHYSICAL-LINE-v1\0'+tag+b'\0'+b''.join(xs)).digest()
    vals=[];offset=0;meta=[];lines=[]
    pieces=raw.split(b'\n');lines=[x+b'\n' for x in pieces[:-1]]+([pieces[-1]] if pieces[-1] else [])
    assert len(lines)==len(classes)
    for i,(line,(status,reason)) in enumerate(zip(lines,classes),1):
        digest=hashlib.sha256(line).digest();term=line.endswith(b'\n')
        vals.append(h(b'line',u(i),u(offset),u(len(line)),digest,b'A' if status=='accepted' else b'R',frame((reason or '').encode()),b'\1' if term else b'\0'))
        m=dict(line=i,offset=offset,length=len(line),sha256=digest.hex(),status=status,terminated_by_lf=term)
        if reason is not None:m['reason']=reason
        meta.append(m);offset+=len(line)
    count=len(vals);acc=sum(s=='accepted' for s,_ in classes);levels=[vals]
    level=1
    while len(levels[-1])>1:
        v=levels[-1];levels.append([h(b'pair',u(level),u(i//2),v[i],v[i+1]) if i+1<len(v) else h(b'odd',u(level),u(i//2),v[i]) for i in range(0,len(v),2)])
        level+=1
    tree=levels[-1][0] if count else h(b'empty')
    root=h(b'root',hashlib.sha256(raw).digest(),u(len(raw)),u(count),u(acc),u(count-acc),tree).hex()
    return root,meta,lines,levels

C=ROOT/'portable_lattice/l15/source-bound-joint/source_bound.py'
D=ROOT/'portable_lattice/l16/physical-line-proof/physical_proof.py'
CONSENSUS=ROOT/'portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py'
Q=ROOT/'portable_lattice/l16/quarantine.py'
def get_raw(path,q):
 r=call(path,q);assert r.returncode==0 and not r.stderr,r.stderr;return r.stdout
def prove(raw,selected,res=None):
 res=resume(raw,len(raw)//2) if res is None else res
 original=call(Q,raw=raw);assert original.returncode==0
 q=json.loads(original.stdout)
 classes={x['line']:('accepted',None) for x in q['accepted']}
 classes.update({x['line']:('rejected',x['reason']) for x in q['rejected']})
 root,meta,lines,_=merkle(raw,[classes[i] for i in range(1,len(classes)+1)])
 rr=invoke(RESUME,res);rq={k:v for k,v in res.items() if k!='operation'}
 cq=dict(source_base64=base64.b64encode(raw).decode(),source_sha256=sha(raw),seams=[dict(resume=rq,resume_receipt_sha256=sha(canon(rr)))])
 cr=invoke(CONSENSUS,cq);assert cr['line_inventory']==meta
 pr=invoke(D,dict(operation='prove',consensus_request=cq,consensus_receipt_sha256=sha(canon(cr)),expected_root=root,selected_ordinals=selected))
 v=dict(operation='verify',expected_root=root,proof=pr['proof'],selected_raw_lines=[dict(line=x['line'],base64=base64.b64encode(lines[x['line']-1]).decode()) for x in pr['proof']['selected_lines']])
 return dict(request=v,stdout_sha256=sha(get_raw(D,v)))
def bind(raw1,raw2,selected1,selected2,**kwargs):
 c=make(raw1,raw2,**kwargs)
 return dict(nested_request=c,nested_stdout_sha256=sha(get_raw(C,c)),before=prove(raw1,selected1,c['before_resume']),after=prove(raw2,selected2,c['after_resume']))
def sample():
 return enc({'rows':[{'a':1,'private':'SECRET_SYNTH'}]},b'\r\n')+b'\n'+enc({'rows':[{}]},b'')
class Tests(unittest.TestCase):
 def good(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stderr),(0,b''));self.assertNotIn(b'SECRET_SYNTH',r.stdout);return json.loads(r.stdout)
 def test_equal_selected_counts_different_support(self):
  raw=sample();q=bind(raw,raw,[1,2],[2,3],cs=[contract('a')],keys=['a']);o=self.good(q)
  self.assertEqual(o['sides']['before']['proof_backed']['qualifying_documents'],1)
  self.assertEqual(o['sides']['after']['proof_backed']['qualifying_documents'],0)
  self.assertEqual(o['sides']['after']['other_supplied']['qualifying_documents'],1)
  self.assertEqual(o['sides']['before']['full_supplied'],o['sides']['after']['full_supplied'])

 def bad(self,q):
  r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
 def test_same_header_wrong_hidden_root_and_stale_pins(self):
  first=enc({'rows':[{'a':1}]});b=first+enc({'rows':[{'b':1}]});a=first+enc({'rows':[{'c':1}]})
  q=bind(b,b,[1],[1],cs=[contract('a')],keys=['a'])
  alt=prove(a,[1]);x=copy.deepcopy(q);x['before']=alt;self.bad(x)
  # D verify allows a self-consistent selective commitment whose complete
  # hidden tree came from different bytes but whose header uses C source SHA.
  _,_,_,lv=merkle(a,[('accepted',None)]*2)
  u=lambda n:n.to_bytes(8,'big')
  root=hashlib.sha256(b'L16-PHYSICAL-LINE-v1\0root\0'+hashlib.sha256(b).digest()+u(len(b))+u(2)+u(2)+u(0)+lv[-1][0]).hexdigest()
  v=copy.deepcopy(alt['request']);v['proof']['source_sha256']=sha(b);v['proof']['root_sha256']=root;v['expected_root']=root
  self.assertTrue(invoke(D,v)['verified']);x=copy.deepcopy(q);x['before']=dict(request=v,stdout_sha256=sha(get_raw(D,v)));self.bad(x)
  for k in ('nested_stdout_sha256',):
   x=copy.deepcopy(q);x[k]='0'*64;self.bad(x)
  x=copy.deepcopy(q);x['after']['stdout_sha256']='0'*64;self.bad(x)
 def test_duplicate_raw_lines_distinct_ordinals(self):
  x=enc({'rows':[{'a':1}]});raw=x+x+b'\xff\n'+enc({'rows':[]},b'')
  q=bind(raw,raw,[1,2,3],[2,4],cs=[contract('a')],keys=['a']);r=self.good(q)
  y,z=r['sides']['before'],r['sides']['after']
  self.assertEqual(y['proof_backed']['qualifying_documents'],2);self.assertEqual(z['proof_backed']['qualifying_documents'],1)
  self.assertEqual(y['physical_counts']['proof_selected_rejected'],1);self.assertEqual(z['physical_counts']['other_supplied_rejected'],1)
  v=copy.deepcopy(q);v['before']['request']['selected_raw_lines'][0]['line']=2;self.bad(v)
 def test_empty_and_rejected_only(self):
  raw=b'\n\xff\n'
  r=self.good(bind(raw,b'',[2],[],cs=[contract('a')],keys=['a']))
  for side in r['sides'].values():self.assertEqual(side['full_supplied']['accepted_documents'],0);self.assertEqual(side['proof_backed']['eligible_parents'],0)
  self.assertEqual(r['sides']['before']['physical_counts']['proof_selected_rejected'],1);self.assertEqual(r['sides']['after']['physical_counts']['total_lines'],0)
 def test_typed_path_recursive_oracle(self):
  docs=[{'x.y':{'0':[{'a':True,'b':None}]}},{'x.y':{'0':[{'a':1,'b':None}]}},{'x.y':{'0':[{'a':1.0}]}},{}]
  raw=b''.join(enc(x,b'\r\n' if i<3 else b'') for i,x in enumerate(docs))
  q=bind(raw,raw,[1,2],[3,4],cs=[contract('a'),contract('b',required=False,nullable=True)],keys=['a','b'],mode='conform',path=[{'key':'x.y'},{'key':'0'},{'index':0}])
  r=self.good(q);self.oracle(q,r,'before',docs,[1,2]);self.oracle(q,r,'after',docs,[3,4])
  self.assertEqual(r['sides']['before']['proof_backed']['qualifying_documents'],1);self.assertEqual(r['sides']['after']['proof_backed']['qualifying_documents'],0)
 def oracle(self,q,r,side,docs,selected):
  req=q['nested_request'];cs={c['key']:c for c in req['child_contracts']};keys=req['witness_subset']['keys'];mode=req['witness_subset']['mode']
  def calc(chosen):
   g=[parents(docs[i-1],req['parent_path']) for i in chosen]
   n=[sum(all(condition(p,cs[k],mode) for k in keys) for p in group) for group in g]
   return dict(accepted_documents=len(g),eligible_documents=sum(bool(x) for x in g),eligible_parents=sum(map(len,g)),qualifying_documents=sum(bool(x) for x in n),qualifying_parents=sum(n))
  allids=set(range(1,len(docs)+1));sel=set(selected)
  self.assertEqual(r['sides'][side]['full_supplied'],calc(allids));self.assertEqual(r['sides'][side]['proof_backed'],calc(sel));self.assertEqual(r['sides'][side]['other_supplied'],calc(allids-sel))
 def test_seeded_small_direct_oracle(self):
  rng=random.Random(1504)
  for _ in range(5):
   docs=[{'rows':[{k:rng.choice([1,True,1.0,None]) for k in 'ab' if rng.randrange(2)} for i in range(rng.randrange(4))]} for j in range(4)]
   raw=b''.join(enc(d) for d in docs);p=sorted(rng.sample(range(1,5),2));q=bind(raw,raw,p,[4],cs=[contract('a'),contract('b',required=False,nullable=True)],keys=['a','b'],mode=rng.choice(['present','nonnull','conform']))
   r=self.good(q);self.oracle(q,r,'before',docs,p);self.oracle(q,r,'after',docs,[4])
 def test_witness_cap_and_selected_boundary(self):
  docs=[{'rows':[{'a':i}]} for i in range(65)];raw=b''.join(enc(d) for d in docs)
  q=bind(raw,b'',list(range(1,65)),[],cs=[contract('a')],keys=['a']);r=self.good(q)
  self.assertEqual(r['sides']['before']['proof_backed']['qualifying_documents'],64);self.assertEqual(r['sides']['before']['other_supplied']['qualifying_documents'],1)
  x=copy.deepcopy(q);x['before']['request']['selected_raw_lines'].append(x['before']['request']['selected_raw_lines'][-1]);self.bad(x)
 def test_nine_valid_input_pin_gates_and_wire(self):
  raw=sample();q=bind(raw,raw,[1],[3],cs=[contract('a')],keys=['a']);deps=json.loads((HERE/'SOURCE_PINS.json').read_text());self.assertEqual(len(deps),9)
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry);marker=root/'marker'
   for d in deps:
    p=root/d['path'];p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/d['path'],p)
   self.assertEqual(call(entry,q).returncode,0)
   for d in deps:
    p=root/d['path'];b=p.read_bytes();code=("open("+repr(str(marker))+").close()\n").encode();p.write_bytes(code+b' '*(len(b)-len(code)));z=call(entry,q);self.assertEqual((z.returncode,z.stdout,z.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists());p.write_bytes(b)
  x=copy.deepcopy(q);x['before']['request']['operation']='prove';self.bad(x)
  for b in (b'{"before":{},"before":{}}',b'{"x":-0}',b'{"x":1.0}',b' '*6291457):
   z=call(CLI,raw=b);self.assertEqual((z.returncode,z.stdout),(2,b''))

 def test_irrelevant_wide_outer_scalar_compatibility(self):
  doc={'rows':[{'a':1}]};plain=enc(doc,b'')
  original=self.good(bind(plain,plain,[1],[1],cs=[contract('a')],keys=['a']))
  for value in (9007199254740992,-int('9'*512)):
   raw=canon(dict(doc=json.dumps(doc,separators=(',',':')),ignored=value))
   q=bind(raw,raw,[1],[1],cs=[contract('a')],keys=['a'])
   # Actual C and D verify receipt pins generated by bind; both qualified.
   self.assertTrue(invoke(D,q['before']['request'])['verified'])
   corrected=self.good(q)
   for side in ('before','after'):
    self.assertEqual(corrected['sides'][side]['full_supplied'],original['sides'][side]['full_supplied'])
    self.assertEqual(corrected['sides'][side]['proof_backed'],original['sides'][side]['proof_backed'])
    self.assertEqual(corrected['sides'][side]['other_supplied'],original['sides'][side]['other_supplied'])
  bad_inner=canon(dict(doc='{"rows":[{"a":9007199254740992}]}',ignored=0))
  c=make(bad_inner,bad_inner,cs=[contract('a')],keys=['a'])
  self.assertEqual(call(C,c).returncode,2)

if __name__=='__main__':unittest.main()


