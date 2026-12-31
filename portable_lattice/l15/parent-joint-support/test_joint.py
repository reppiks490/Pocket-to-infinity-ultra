"""Independent literal recursion and direct subset oracle."""
import copy,itertools,json,random,subprocess,sys,unittest
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent
CLI=HERE/'joint_support.py'
METRICS=('present','nonnull','conform')
def contract(key,kind='integer',required=True,nullable=False,cardinality=None):
    return dict(key=key,allowed_kind=kind,required=required,nullable=nullable,cardinality=cardinality)
def req(before,after,contracts=None,path=None):
    return dict(before=before,after=after,parent_path=[{'key':'rows'},{'any_index':True}] if path is None else path,child_contracts=[contract(k) for k in 'abc'] if contracts is None else contracts)
def doc(rows):return {'rows':rows}
def call(request,raw=None):
    return subprocess.run([sys.executable,'-I','-B',str(CLI)],input=json.dumps(request,ensure_ascii=False,separators=(',',':')).encode() if raw is None else raw,capture_output=True,timeout=30)
def run(request):
    p=call(request)
    if p.returncode!=0 or p.stderr:raise AssertionError((p.returncode,p.stderr))
    return json.loads(p.stdout)
def row(report,*keys):return next(s for s in report['subsets'] if s['keys']==list(keys))
def oracle_select(value,path):
    if not path:
        return [value] if type(value) is dict else []
    tag,arg=next(iter(path[0].items()))
    if tag=='key':
        return oracle_select(value[arg],path[1:]) if type(value) is dict and arg in value else []
    if type(value) is not list:return []
    if tag=='index':return oracle_select(value[arg],path[1:]) if arg<len(value) else []
    return [v for item in value for v in oracle_select(item,path[1:])]
def oracle_condition(parent,c,mode):
    k=c['key']
    if mode=='present':return k in parent
    if mode=='nonnull':return k in parent and parent[k] is not None
    if k not in parent:return not c['required']
    v=parent[k]
    if v is None:return c['nullable']
    t={'integer':int,'boolean':bool,'real':float,'string':str,'array':list,'object':dict}[c['allowed_kind']]
    if type(v) is not t:return False
    card=c['cardinality']
    return card is None or card['min']<=len(v)<=card['max']
def direct(request,r):
    cs={c['key']:c for c in request['child_contracts']}
    for side in ('before','after'):
        groups=[oracle_select(d,request['parent_path']) for d in request[side]]
        N=sum(map(len,groups));D=len(groups);E=sum(bool(g) for g in groups)
        assert r['denominators'][side]==dict(eligible_parents=N,documents=D,documents_with_eligible_parent=E)
        for s in r['subsets']:
            for m in METRICS:
                nr=[sum(all(oracle_condition(p,cs[k],m) for k in s['keys']) for p in g) for g in groups]
                p,d=sum(nr),sum(n>0 for n in nr)
                o=s[m][side]
                assert o['parents']==p and o['documents']==d
                for key,num,den in [('parent_fraction',p,N),('document_fraction',d,D),('eligible_document_fraction',d,E)]:
                    assert o[key]==({'numerator':num,'denominator':den} if den else None)
    for s in r['subsets']:
        for m in METRICS:
            expr=s[m]
            assert expr['delta']['parents']==expr['after']['parents']-expr['before']['parents']
            assert expr['delta']['documents']==expr['after']['documents']-expr['before']['documents']
            for k in ('parent_fraction','document_fraction','eligible_document_fraction'):
                b,a=expr['before'][k],expr['after'][k]
                expected=None if b is None or a is None else Fraction(a['numerator'],a['denominator'])-Fraction(b['numerator'],b['denominator'])
                assert expr['delta'][k]==(None if expected is None else {'numerator':expected.numerator,'denominator':expected.denominator})
    # Independent enumeration of minimal all-zero subsets; eligible parents are necessary to classify.
    for side in ('before','after'):
        for m in METRICS:
            z={tuple(x['keys']):x[m][side]['parents'] for x in r['subsets']}
            want={keys for keys,n in z.items() if not n and all(z.get(keys[:i]+keys[i+1:],1)>0 for i in range(len(keys)))} if r['denominators'][side]['eligible_parents'] else None
            actual=r['frontier'][side][m]
            assert (None if actual is None else {tuple(x['keys']) for x in actual})==want
            if actual is not None:
                for witness in actual:
                    keys=tuple(witness['keys'])
                    assert witness['parents']==witness['documents']==0
                    proper={keys[:i]+keys[i+1:] for i in range(len(keys))}
                    assert {tuple(x['keys']) for x in witness['immediate_proper_subsets']}==proper
                    for item in witness['immediate_proper_subsets']:
                        t=tuple(item['keys'])
                        if t:
                            expected=next(q[m][side] for q in r['subsets'] if tuple(q['keys'])==t)
                            assert (item['parents'],item['documents'])==(expected['parents'],expected['documents'])
                        else:
                            den=r['denominators'][side]
                            assert (item['parents'],item['documents'])==(den['eligible_parents'],den['documents_with_eligible_parent'])
class Test(unittest.TestCase):
    def test_equal_pairwise_different_triples(self):
        even=[{},dict(a=1,b=1),dict(a=1,c=1),dict(b=1,c=1)]
        odd=[dict(a=1),dict(b=1),dict(c=1),dict(a=1,b=1,c=1)]
        q=req([doc(even)],[doc(odd)]);r=run(q);direct(q,r)
        for s in r['subsets']:
            if len(s['keys'])<3:
                self.assertEqual(s['present']['delta']['parents'],0)
        self.assertEqual(row(r,'a','b','c')['present']['delta']['parents'],1)
        self.assertEqual([x['keys'] for x in r['frontier']['before']['present']],[['a','b','c']])
        self.assertEqual(r['frontier']['after']['present'],[])
    def test_document_existence_not_pooling(self):
        q=req([doc([{'a':1},{'b':1},{'a':1}]),doc([]),{}],[doc([{'a':1,'b':1}])], [contract('a'),contract('b')])
        r=run(q);direct(q,r);self.assertEqual(row(r,'a','b')['present']['before']['documents'],0)
        self.assertEqual(row(r,'a')['present']['before']['parents'],2)
        self.assertEqual(row(r,'a')['present']['before']['documents'],1)
    def test_optional_nullable_cardinality(self):
        c=[contract('a',required=False),contract('b',nullable=True),contract('c','array',cardinality={'min':1,'max':2})]
        q=req([doc([{'b':None,'c':[]},{'b':True,'c':[1]},{'a':1.0,'b':1,'c':[1,2,3]},{'b':None,'c':[0]}])],[],c)
        r=run(q);direct(q,r);self.assertEqual(row(r,'a','b','c')['conform']['before']['parents'],1)
        self.assertEqual(row(r,'a','b','c')['nonnull']['before']['parents'],1)
    def test_empty_and_wrong_parent(self):
        q=req([doc([None,3]),doc([]),{}],[],[contract('a')])
        r=run(q);direct(q,r);self.assertIsNone(r['frontier']['before']['present']);self.assertIsNone(row(r,'a')['present']['before']['parent_fraction']);self.assertEqual(row(r,'a')['present']['before']['document_fraction']['numerator'],0)
    def test_typed_paths(self):
        q=req([{'x.y':{'0':[{'a':1},None]}},{'x.y':{'0':[{}, {'a':True}]}}],[{'x.y':{'0':[{'a':1.0}]}}],[contract('a')],[{'key':'x.y'},{'key':'0'},{'index':0}])
        direct(q,run(q))
    def test_root_and_eight_children(self):
        c=[contract(str(k)) for k in range(8)];q=req([{str(k):k for k in range(8)}],[{}],c,[])
        r=run(q);direct(q,r);self.assertEqual(len(r['subsets']),255);self.assertEqual(len(r['frontier']['after']['conform']),8)
    def test_seeded_recursive_oracle(self):
        rng=random.Random(1952)
        c=[contract('a',required=False),contract('b','boolean',nullable=True),contract('c','array',cardinality={'min':1,'max':2})]
        v=[None,1,False,1.0,'x',[],[0],[0,1,2],{}]
        for _ in range(40):
            def side():
                docs=[]
                for i in range(rng.randrange(5)):
                    rows=[]
                    for j in range(rng.randrange(5)):
                        rows.append(rng.choice([None,False,{k:rng.choice(v) for k in 'abc' if rng.randrange(2)}]))
                    docs.append(rng.choice([{},doc(rows),doc(None)]))
                return docs
            q=req(side(),side(),c)
            direct(q,run(q))
    def test_refusal(self):
        q=req([],[]);bad=[dict(q,child_contracts=[]),dict(q,child_contracts=[contract(str(i)) for i in range(9)]),dict(q,child_contracts=[contract('a'),contract('a')]),dict(q,parent_path=[{'any_index':1}]),dict(q,before=[{'ignored':float('inf')}]),dict(q,unclaimed=1)]
        for b in bad:
            p=call(b);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"invalid_parent_joint_support"}\n'))
        for raw in [b'{"before":[],"before":[]}',b'\xff',b' '*1048577,b'{"x":NaN}']:
            p=call(q,raw);self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"invalid_parent_joint_support"}\n'))
    def test_pinned_context_receipt(self):
        q=req([doc([{'a':1},{'b':1}])],[]);r=run(q)
        p=subprocess.run([sys.executable,'-I','-B',str(HERE.parent/'parent-context'/'parent_context.py')],input=json.dumps(dict(q,parent_kind='object',parent_cardinality=None,co_occurrence=None)).encode(),capture_output=True,timeout=30)
        self.assertEqual(p.returncode,0);self.assertEqual(p.stderr,b'')
        import hashlib
        self.assertEqual(r['parent_context_stdout_sha256'],hashlib.sha256(p.stdout).hexdigest())
    def test_pin_tamper_before_activation(self):
        import tempfile,shutil
        q=req([],[])
        for victim in ('nested_shape.py','parent-context/parent_context.py'):
            with tempfile.TemporaryDirectory() as t:
                base=Path(t)/'l15';dst=base/'parent-joint-support';dst.mkdir(parents=True)
                shutil.copyfile(CLI,dst/CLI.name)
                for dep in ('nested_shape.py','parent-context/parent_context.py'):
                    target=base/dep;target.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(HERE.parent/dep,target)
                target=base/victim
                marker=base/'ran'
                # A harmless marker would reveal accidental activation of altered source.
                target.write_text("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n")
                p=subprocess.run([sys.executable,'-I','-B',str(dst/CLI.name)],input=json.dumps(q).encode(),capture_output=True,timeout=30)
                self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"pinned_dependency_mismatch"}\n'))
                self.assertFalse(marker.exists())
                target.unlink()
                p=subprocess.run([sys.executable,'-I','-B',str(dst/CLI.name)],input=json.dumps(q).encode(),capture_output=True,timeout=30)
                self.assertEqual((p.returncode,p.stdout,p.stderr),(2,b'',b'{"error":"pinned_dependency_mismatch"}\n'))
    def test_terminal_bound_and_unselected_invalid(self):
        q=req([doc([{}]*1000),doc([{}]*1000),doc([{}]*48)],[],[contract('a')])
        r=run(q);self.assertEqual(r['denominators']['before']['eligible_parents'],2048)
        q['before'][-1]['rows'].append({})
        self.assertEqual(call(q).returncode,2)
        for extra in [float('inf'),{'bad':9007199254740992},'a'*4097]:
            q=req([{'rows':[{}],'unused':extra}],[],[contract('a')])
            p=call(q);self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_no_scalar_payload_echo(self):
        secret='synthetic-value-must-not-appear'
        q=req([doc([{'a':secret,'unselected':secret}])],[],[contract('a','string')])
        p=call(q);self.assertEqual(p.returncode,0);self.assertNotIn(secret.encode(),p.stdout)
        direct(q,json.loads(p.stdout))
    def test_contract_order_and_input_literals(self):
        cs=[contract('🙂'),contract(''),contract('a/b'),contract('a.b')]
        q=req([{k['key']:1 for k in cs}],[{}],cs,[])
        r=run(q);direct(q,r)
        q['child_contracts']=list(reversed(cs));s=run(q)
        self.assertEqual(r['subsets'],s['subsets']);self.assertEqual(r['frontier'],s['frontier'])
        self.assertNotEqual(r['canonical_request_sha256'],s['canonical_request_sha256'])
if __name__=='__main__':unittest.main()
