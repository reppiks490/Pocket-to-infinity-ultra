import base64,copy,hashlib,json,pathlib,random,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CLI=HERE/'slice_a3.py'
A=ROOT/'portable_lattice/l13/contract-check/contract_check.py'
C=ROOT/'portable_lattice/l13/contract-diagnosis/contract_diagnosis.py'
HEADERS=['physical_ordinal','line_sha256','left_support','right_support']
CONTRACT=dict(fields=[dict(name='a',types=['integer'],required=True,nullable=False),dict(name='b',types=['string'],required=True,nullable=False)],unknown_fields='reject')
RULES=[dict(name='a_required',field='a',reason='missing_required',observed_kind='absent'),dict(name='b_null',field='b',reason='null_disallowed',observed_kind='null')]
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def utf(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def rawsha(b):return hashlib.sha256(b).hexdigest()
def proc(path,v):return subprocess.run([sys.executable,'-I','-B',str(path)],input=v if type(v) is bytes else utf(v),capture_output=True)
def actual(path,v):
    r=proc(path,v)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def token(v):return 'L14_'+base64.urlsafe_b64encode(enc(v)).decode().rstrip('=')
def root_for(rows):
    # Independent literal known reviewed L14 range hash grammar and safe table
    # token encoding; no project proof/commit helpers used as oracle.
    def u(x):return x.to_bytes(8,'big')
    def frame(x):return u(len(x))+x
    def h(tag,*xs):return hashlib.sha256(b'L14-RANGE-v1\0'+tag+b'\0'+b''.join(xs)).digest()
    def line(row):return (','.join(token(x) for x in row)+'\n').encode('ascii')
    n=len(rows);c=len(HEADERS);hd=h(b'header',u(c),frame(line(HEADERS)))
    levels=[h(b'leaf',hd,u(n),u(i),frame(line(r))) for i,r in enumerate(rows)]
    level=1
    while len(levels)>1:
        levels=[h(b'pair',u(level),u(i//2),levels[i],levels[i+1]) if i+1<len(levels) else h(b'odd',u(level),u(i//2),levels[i]) for i in range(0,len(levels),2)]
        level+=1
    tree=levels[0] if levels else h(b'empty',hd,u(0))
    return h(b'root',hd,u(n),u(c),tree).hex()
def ranges(ids):
    out=[]
    for i in sorted(ids):
        if out and out[-1]['end']==i:out[-1]['end']+=1
        else:out.append(dict(start=i,end=i+1))
    return out
def build(rows,queries=('a_required','b_null'),contract=CONTRACT,rules=RULES):
    # Fixture rows are either known dicts or deliberately invalid bytes.
    # Independently build exact physical ordinal/hash accepted array.
    qs=[[x] if type(x) is str else list(x) for x in queries]
    data=[];accepted=[];table=[]
    for i,r in enumerate(rows,1):
        b=utf(r)+b'\n' if type(r) is dict else r;data.append(b)
        if type(r) is not dict:continue
        d=rawsha(b);accepted.append(dict(line=i,sha256=d,record=r))
        flags={'a_required':'a' not in r,'b_null':'b' in r and r['b'] is None}
        table.append([i,d,all(flags[n] for n in qs[0]),all(flags[n] for n in qs[1])])
    raw=b''.join(data)
    q=dict(source_base64=base64.b64encode(raw).decode(),source_sha256=rawsha(raw),accepted_sha256=rawsha(utf(accepted)),contract=contract)
    c=dict(**q,receipt_sha256=rawsha(utf(actual(A,q))),rules=rules)
    return dict(diagnosis_request=c,diagnosis_receipt_sha256=rawsha(utf(actual(C,c))),
        left_query=dict(rule_names=qs[0],ranges=ranges(i for i,r in enumerate(table) if r[2])),
        right_query=dict(rule_names=qs[1],ranges=ranges(i for i,r in enumerate(table) if r[3])),
        expected_root=root_for(table)),table
def fixture():
    return build([{'b':None},b'\xff\n',{'b':'x'},{'a':1,'b':None},{'a':2,'b':'ok'},{'a':True,'b':'y'}])
class Tests(unittest.TestCase):
    def test_overlap_physical(self):
        x,t=fixture();y=actual(CLI,x)
        self.assertEqual(y['status'],'verified');self.assertEqual(y['counts'],dict(lines=6,accepted=5,rejected=1,left=2,right=2,overlap=1,union=3))
        self.assertEqual(y['union_proof']['ranges'],[dict(start=0,end=3)])
        self.assertEqual(y['selected_ordinal_digests']['union'],rawsha(enc([1,3,4])))
        self.assertEqual(y['root_sha256'],root_for(t));self.assertNotIn('L14_',json.dumps(y));self.assertNotIn('selected_rows',json.dumps(y));self.assertNotIn('source_base64',json.dumps(y))
    def test_held_and_empty(self):
        x,_=build([{'b':'x'}]);y=actual(CLI,x);self.assertEqual(y['status'],'withheld_empty_support');self.assertIsNone(y['union_proof'])
        self.assertEqual(y['counts']['left'],1);self.assertEqual(y['counts']['right'],0)
        x,_=build([]);y=actual(CLI,x);self.assertEqual(y['status'],'verified_empty_table');self.assertEqual(y['counts']['union'],0);self.assertEqual(y['union_proof']['ranges'],[])
    def test_refusals(self):
        x,_=fixture()
        for mutate in [lambda q:q.update(expected_root='0'*64),lambda q:q.update(diagnosis_receipt_sha256='0'*64),lambda q:q['left_query'].update(ranges=[dict(start=0,end=1)]),lambda q:q['left_query'].update(ranges=[dict(start=0,end=1),dict(start=1,end=2)]),lambda q:q['left_query'].update(rule_names=['unknown']),lambda q:q['left_query'].update(rule_names=['b_null']),lambda q:q['left_query'].update(ranges=[dict(start=False,end=2)]),lambda q:q['diagnosis_request'].update(accepted_sha256='0'*64)]:
            z=copy.deepcopy(x);mutate(z);r=proc(CLI,z);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for raw in [b'{"a":1,"a":1}',b'\xff',b'[]',b' '*4194305]:
            self.assertEqual(proc(CLI,raw).returncode,2)
    def test_oracle(self):
        rng=random.Random(30031)
        for _ in range(25):
            rows=[]
            for i in range(9):
                r={}
                if rng.random()<.6:r['a']=rng.choice([1,True,None,1.0,'x'])
                if rng.random()<.7:r['b']=rng.choice([None,'y',False,2])
                if rng.random()<.3:r['z']=0
                rows.append(r if rng.random()<.8 else b'bad\n')
            x,t=build(rows);y=actual(CLI,x)
            l={i for i,r in enumerate(t) if r[2]};r={i for i,row in enumerate(t) if row[3]}
            self.assertEqual(y['counts']['left'],len(l));self.assertEqual(y['counts']['right'],len(r));self.assertEqual(y['counts']['overlap'],len(l&r));self.assertEqual(y['counts']['union'],len(l|r))
            self.assertEqual(y['root_sha256'],root_for(t))
            if t and (not l or not r):self.assertIsNone(y['union_proof'])
            else:self.assertEqual(y['union_proof']['ranges'],ranges(l|r))
    def test_multi_rule_query(self):
        x,t=build([{'b':None},{'b':'x'},{'a':1,'b':None}],queries=(['b_null','a_required'],'a_required'))
        y=actual(CLI,x);self.assertEqual(y['counts']['left'],1);self.assertEqual(y['counts']['right'],2);self.assertEqual(y['counts']['overlap'],1)
        self.assertEqual(y['root_sha256'],root_for(t))
        x['left_query']['rule_names'].reverse();self.assertEqual(actual(CLI,x)['root_sha256'],root_for(t))
    def test_caps(self):
        x,_=build([{'b':'x'} if i%2==0 else {'a':1,'b':None} for i in range(33)])
        self.assertEqual(proc(CLI,x).returncode,2) # 17 ranges on left
        rows=[]
        for i in range(17):rows.extend([{'b':'x'} if i%2==0 else {'a':1,'b':None},{'a':1,'b':'ok'}])
        x,_=build(rows);self.assertEqual(proc(CLI,x).returncode,2) # union 17 ranges, sides ≤16
        x,_=build([{'b':None} for i in range(1000)]);self.assertEqual(proc(CLI,x).returncode,0)
        x,_=fixture();b=utf(x);self.assertEqual(proc(CLI,b+b' '*(4194304-len(b))).returncode,0)
        self.assertEqual(proc(CLI,b+b' '*(4194305-len(b))).returncode,2)
    def test_query_order(self):
        x,_=fixture();y=copy.deepcopy(x);y['diagnosis_request']['rules'].reverse()
        # C receipt includes input hash, so changed raw input needs new pinned receipt.
        y['diagnosis_receipt_sha256']=rawsha(utf(actual(C,y['diagnosis_request'])))
        result=actual(CLI,y);self.assertEqual(result['root_sha256'],x['expected_root'])
    def test_tamper_gate(self):
        import shutil,tempfile
        req,_=fixture()
        with tempfile.TemporaryDirectory() as t:
            root=pathlib.Path(t)/'portable_lattice';shutil.copytree(ROOT/'portable_lattice',root)
            cli=root/'l20/compositional-acceptance-v2/slice-a3/slice_a3.py'
            for relative in ('l01/schema_drift.py','l06/missingness.py','l16/quarantine.py','l13/contract-check/contract_check.py','l13/contract-diagnosis/contract_diagnosis.py','l14/inert_table.py','l14/range-proof/range_proof.py','l14/multi-range-proof/multi_range.py','l14/proof-union/proof_union.py'):
                p=root/relative;b=p.read_bytes();marker=root/'MARKER'
                p.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('unsafe')\n").encode()+b)
                r=proc(cli,req);self.assertEqual(r.returncode,2);self.assertFalse(marker.exists());self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr)
                p.write_bytes(b)
if __name__=='__main__':unittest.main()
