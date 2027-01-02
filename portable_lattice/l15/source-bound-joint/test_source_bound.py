"""Direct physical line/typed parent witness count oracle and actual producer checkpoints."""
from pathlib import Path
import base64,hashlib,itertools,json,random,subprocess,sys,unittest,copy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'source_bound.py';RESUME=ROOT/'portable_lattice/l16/stream-resume/stream_resume.py'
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
def oracle(q,out,side,raw,accepted_ordinals,docs):
    x=out['sources'][side];j=out['joint_support'];lines=physical(raw)
    assert x['source_sha256']==sha(raw) and x['counts']==dict(lines=len(lines),accepted=len(docs),rejected=len(lines)-len(docs))
    expected=[dict(accepted_document_ordinal=i,physical_line=k,physical_line_sha256=sha(lines[k-1]),document_sha256=sha(canon(d))) for i,(k,d) in enumerate(zip(accepted_ordinals,docs),1)]
    assert x['accepted_document_bindings']==expected and x['accepted_documents_sha256']==sha(canon(docs))
    groups=[parents(d,q['parent_path']) for d in docs];c={r['key']:r for r in q['child_contracts']}
    assert j['denominators'][side]==dict(eligible_parents=sum(map(len,groups)),documents=len(docs),documents_with_eligible_parent=sum(bool(g) for g in groups))
    for s in j['subsets']:
        for m in ('present','nonnull','conform'):
            counts=[sum(all(condition(p,c[k],m) for k in s['keys']) for p in group) for group in groups]
            assert s[m][side]['parents']==sum(counts)
            assert s[m][side]['documents']==sum(bool(n) for n in counts)
    sub=q['witness_subset'];w=[]
    for b,g in zip(expected,groups):
        n=sum(all(condition(p,c[k],sub['mode']) for k in sub['keys']) for p in g)
        if n:w.append(dict(b,eligible_parent_count=len(g),qualifying_parent_count=n))
    assert x['selected_support']==dict(parent_count=sum(i['qualifying_parent_count'] for i in w),document_count=len(w),witnesses=w[:8],omitted_document_count=max(0,len(w)-8))
class Test(unittest.TestCase):
    def test_equal_physical_counts_hide_triple_and_parent_shift(self):
        before=[{'rows':[{},dict(a=1,b=1),dict(a=1,c=1),dict(b=1,c=1)]},{}]
        after=[{'rows':[dict(a=1),dict(b=1),dict(c=1),dict(a=1,b=1,c=1)]},{'rows':[{}]}]
        b=enc(before[0],b'\r\n')+b'\n'+enc(before[1],b'')
        a=enc(after[0])+b'{"doc":{"rows":[]}}\n'+enc(after[1],b'')
        q=make(b,a,seam1=len(enc(before[0],b'\r')));o=result(q)
        oracle(q,o,'before',b,[1,3],before);oracle(q,o,'after',a,[1,3],after)
        self.assertEqual(o['sources']['before']['counts'],o['sources']['after']['counts'])
        self.assertEqual(o['sources']['before']['selected_support']['parent_count'],0);self.assertEqual(o['sources']['after']['selected_support']['parent_count'],1)
    def test_rejected_lines_never_phantom_documents(self):
        b=b'{"doc":{"x":1}}\n\xff\n\n';a=b''
        q=make(b,a,cs=[contract('a')],keys=['a'],path=[])
        o=result(q);oracle(q,o,'before',b,[],[]);oracle(q,o,'after',a,[],[])
        self.assertEqual(o['joint_support']['denominators']['before']['documents'],0)
    def test_inner_invalid_refuses_whole_query(self):
        for bad in [b'{"ignored":1}',b'{"doc":null}',b'{"doc":4}',b'{"doc":"not json"}',b'{"doc":"{\\"a\\":1,\\"a\\":2}"}',b'{"doc":"NaN"}',b'{"doc":"9007199254740992"}']:
            q=make(bad, b'',cs=[contract('a')],keys=['a'],path=[])
            p=call(CLI,q);self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_literal_nested_and_value_types(self):
        ds=[{'x.y':{'0':[{'a':1.0,'b':None},{'a':True}]}},{'x.y':{'0':[{'b':1,'a':1}]}}]
        raw=enc(ds[0],b'\r\n')+enc(ds[1],b'')
        q=make(raw,raw,cs=[contract('a'),contract('b',required=False,nullable=True)],keys=['a','b'],mode='conform',path=[{'key':'x.y'},{'key':'0'},{'index':0}])
        o=result(q);oracle(q,o,'before',raw,[1,2],ds);oracle(q,o,'after',raw,[1,2],ds)
    def test_witness_cap_and_no_value_echo(self):
        ds=[{'rows':[{'a':i,'private':'SECRET_SYNTH_'+str(i)}]} for i in range(12)]
        raw=b''.join(enc(x) for x in ds);q=make(raw,b'',cs=[contract('a')],keys=['a'])
        o=result(q);oracle(q,o,'before',raw,list(range(1,13)),ds);self.assertEqual(o['sources']['before']['selected_support']['omitted_document_count'],4)
        self.assertNotIn('SECRET_SYNTH',json.dumps(o))
    def test_checkpoint_and_chunk_tamper(self):
        raw=enc({'rows':[{'a':1}]});q=make(raw,raw,cs=[contract('a')],keys=['a'])
        for side in ('before_resume','after_resume'):
            for field in ('checkpoint','source_sha256','suffix_sha256'):
                b=copy.deepcopy(q)
                if field=='checkpoint':b[side][field]['pending_bytes']+=1
                else:b[side][field]='0'*64
                r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_seeded_physical_support_oracle(self):
        rng=random.Random(41)
        for _ in range(12):
            d=[{'rows':[dict((k,rng.choice([None,1,False,1.0])) for k in 'ab' if rng.randrange(2)) for i in range(rng.randrange(4))]} for j in range(rng.randrange(1,5))]
            raw=b'\n'+b''.join(enc(x,b'\r\n') for x in d)+b'\xff'
            q=make(raw,b'',cs=[contract('a'),contract('b',required=False,nullable=True)],keys=['a','b'],mode=rng.choice(['present','nonnull','conform']),seam1=rng.randrange(len(raw)+1))
            oracle(q,result(q),'before',raw,list(range(2,len(d)+2)),d)
    def test_actual_joint_and_line_receipt_hashes(self):
        docs=[{'rows':[{'a':1},{'a':2}]},{}];raw=enc(docs[0])+b'\n'+enc(docs[1],b'')
        q=make(raw,b'',cs=[contract('a')],keys=['a']);o=result(q)
        p=call(ROOT/'portable_lattice/l15/parent-joint-support/joint_support.py',dict(before=docs,after=[],parent_path=q['parent_path'],child_contracts=q['child_contracts']))
        self.assertEqual(p.returncode,0);self.assertEqual(o['joint_support_stdout_sha256'],sha(p.stdout));self.assertEqual(o['joint_support'],json.loads(p.stdout))
        for side,source in [('before',raw),('after',b'')]:
            p=call(RESUME,q[side+'_resume']);self.assertEqual(p.returncode,0);self.assertEqual(o['sources'][side]['resume_stdout_sha256'],sha(p.stdout))
            p=call(ROOT/'portable_lattice/l16/quarantine.py',raw=source);self.assertEqual(p.returncode,0);self.assertEqual(o['sources'][side]['monolithic_stdout_sha256'],sha(p.stdout))
    def test_pin_tamper_and_missing(self):
        import tempfile,shutil
        q=make(enc({'rows':[{'a':1}]}),b'',cs=[contract('a')],keys=['a'])
        paths=('portable_lattice/l15/nested_shape.py','portable_lattice/l15/parent-context/parent_context.py','portable_lattice/l15/parent-joint-support/joint_support.py','portable_lattice/l16/quarantine.py','portable_lattice/l16/chunk-stream/stream_quarantine.py','portable_lattice/l16/stream-resume/stream_resume.py')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry)
            for f in paths:
                d=root/f;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,d)
            for f in paths:
                d=root/f;original=d.read_bytes();marker=root/'ran'
                payload=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()
                d.write_bytes(payload+b' '*(len(original)-len(payload)))
                r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
                d.unlink();r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
                d.write_bytes(original)
            self.assertEqual(call(entry,q).stdout,call(CLI,q).stdout)
    def test_wire_and_selected_witness_refusal(self):
        raw=enc({'rows':[{'a':1}]});q=make(raw,b'',cs=[contract('a')],keys=['a'])
        for b in [dict(q,witness_subset={'keys':['missing'],'mode':'present'}),dict(q,witness_subset={'keys':['a','a'],'mode':'present'}),dict(q,witness_subset={'keys':['a'],'mode':'wrong'}),dict(q,extra=1),dict(q,document_field='other'),dict(q,document_field='x'*129)]:
            r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
        for b in [b'{"x":1.0}',b'{"x":-0}',b'{"before_resume":{},"before_resume":{}}',b'\xff',b' '*(2*1024*1024+1)]:
            r=call(CLI,raw=b);self.assertEqual((r.returncode,r.stdout),(2,b''))
        raw=b'\n'*257
        b=make(raw,b'',cs=[contract('a')],keys=['a']);r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_explicit_scalar_inner_value_is_document_not_inferred_parent(self):
        docs=[None,True,1,1.0,"literal",[{'a':1}]]
        raw=b''.join(enc(x) for x in docs)
        q=make(raw,b'',cs=[contract('a')],keys=['a'],path=[{'any_index':True}])
        o=result(q);oracle(q,o,'before',raw,list(range(1,7)),docs)
        self.assertEqual(o['sources']['before']['selected_support']['document_count'],1)
if __name__=='__main__':unittest.main()
