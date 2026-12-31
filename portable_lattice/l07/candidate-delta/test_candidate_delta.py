import copy, hashlib, json, pathlib, random, subprocess, sys, tempfile, unittest, importlib.util
D=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("candidate_delta",D/"candidate_delta.py")
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
def fixture():
    req=json.loads((D.parent/"ambiguity-explanation/example.json").read_text())
    # A: same nominal terminal, bridge identity replaced; B: exact edge swap;
    # C: existing orphan path must stay withheld.
    for side in ('before','after'):
        snap=req['impact'][side]
        snap['bridges'][0]['target']=1;snap['bridges'][1]['target']=1
    req['impact']['after']['bridges'][0]['bid']='A3'
    req['impact']['after']['bridges'][2]['target']=2
    req['impact']['after']['bridges'][3]['target']=1
    return bind(req)
def bind(req):
    req['impact_sha256']=M.C.sha(M.C.B.audit(req['impact']))
    return {'explanation':req,'explanation_sha256':M.C.sha(M.C.audit(req))}
def redigest(req):
    return bind(req['explanation'])
def cli(req):
    return subprocess.run([sys.executable,'-I','-B',str(D/'candidate_delta.py')],input=M.C.canon(req),capture_output=True)
class Tests(unittest.TestCase):
    def test_fixed(self):
        r=M.audit(fixture());a,b,c=r['children']
        self.assertEqual((a['before_class'],a['after_class']),('convergent_unique',)*2)
        self.assertEqual(a['bridges']['counts'],{'before':2,'after':2,'retained':1,'added':1,'removed':1})
        self.assertEqual(a['terminals']['counts']['retained'],1)
        self.assertEqual(b['bridges']['counts']['retained'],2);self.assertEqual(b['terminals']['counts']['retained'],2)
        self.assertEqual(b['edges']['counts'],{'before':2,'after':2,'retained':0,'added':2,'removed':2})
        self.assertEqual(c['comparison'],'withheld');self.assertIsNone(c['edges'])
        self.assertFalse(r['actual_resolution_performed'])
        self.assertNotIn('VALUE_SECRET',json.dumps(r))
    def test_reorder(self):
        q=fixture();q['explanation']['impact']['after']=copy.deepcopy(q['explanation']['impact']['before'])
        for k in ('bridges','parents'):q['explanation']['impact']['after'][k].reverse()
        r=M.audit(redigest(q))
        for c in r['children'][:2]:
            self.assertEqual(c['edges']['counts']['added'],0);self.assertEqual(c['edges']['counts']['removed'],0)
    def test_invalid_identity(self):
        for state in ('absent','null','duplicate'):
            q=fixture();b=q['explanation']['impact']['after']['bridges']
            if state=='absent':del b[0]['bid']
            elif state=='null':b[0]['bid']=None
            else:b[0]['bid']=b[1]['bid']
            self.assertEqual(M.audit(redigest(q))['children'][0]['comparison'],'withheld')
        for v in ('absent','null','duplicate'):
            q=fixture();p=q['explanation']['impact']['after']['parents']
            if v=='absent':del p[0]['pid']
            elif v=='null':p[0]['pid']=None
            else:p[0]['pid']=p[1]['pid']
            self.assertEqual(M.audit(redigest(q))['children'][0]['comparison'],'withheld')
    def test_nonambiguous(self):
        q=fixture();q['explanation']['impact']['after']['bridges'].pop(0)
        r=M.audit(redigest(q));self.assertEqual(r['children'][0]['comparison'],'withheld')
    def test_exact_types(self):
        q=fixture();b=q['explanation']['impact']['before']['bridges'];a=q['explanation']['impact']['after']['bridges']
        b[0]['bid']=True;b[1]['bid']=1;a[0]['bid']=1.0;a[1]['bid']=1
        r=M.audit(redigest(q))['children'][0]
        self.assertEqual(r['bridges']['counts']['retained'],1)
        b[0]['bid']=-0.0;a[0]['bid']=0.0
        self.assertEqual(M.audit(redigest(q))['children'][0]['bridges']['counts']['retained'],1)
    def test_oracle(self):
        rng=random.Random(20261231)
        for _ in range(100):
            q=fixture();s=q['explanation']['impact'];sets={}
            for side in ('before','after'):
                snap=s[side];bs=rng.sample(range(10),rng.randrange(2,7));es={(i,rng.randrange(1,3)) for i in bs}
                snap['bridges']=[{'bid':i,'k':'a','target':j} for i,j in es]
                rng.shuffle(snap['bridges']);sets[side]=es
            s['children']=s['children'][:1]
            c=M.audit(redigest(q))['children'][0]
            self.assertEqual(c['edges']['counts']['retained'],len(sets['before']&sets['after']))
            self.assertEqual(c['edges']['counts']['added'],len(sets['after']-sets['before']))
            self.assertEqual(c['edges']['counts']['removed'],len(sets['before']-sets['after']))
    def test_refusals(self):
        q=fixture();q['explanation_sha256']='0'*64
        self.assertNotEqual(cli(q).returncode,0)
        q=fixture();q['explanation']['impact_sha256']='0'*64
        self.assertNotEqual(cli(q).returncode,0)
        for raw in (b'{"a":1,"a":2}',b'\xff',b'{}',b' '* (M.MAX_INPUT+1)):
            r=subprocess.run([sys.executable,'-I','-B',str(D/'candidate_delta.py')],input=raw,capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
    def test_cli(self):
        q=fixture();r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.C.canon(M.audit(q))+b'\n')
    def test_terminal_ambiguity_identity_safe(self):
        q=fixture();s=q['explanation']['impact']
        s['children']=s['children'][:1]
        for side in ('before','after'):
            s[side]['parents'].append({'k':1,'pid':'P3'})
        r=M.audit(redigest(q))['children'][0]
        self.assertEqual(r['comparison'],'compared')
        self.assertEqual(r['before_class'],'unresolved_path_or_identity')
        self.assertEqual(r['edges']['counts']['before'],4)
        self.assertEqual(r['terminals']['counts']['before'],2)
    def test_dependency_pin_marker(self):
        import shutil
        for rel,_,_ in M.PINS:
            with tempfile.TemporaryDirectory() as tmp:
                root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice')
                path=root/rel;mark=root/'marker'
                path.write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
                run=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l07/candidate-delta/candidate_delta.py')],input=b'{}',capture_output=True)
                self.assertEqual(run.returncode,2);self.assertFalse(mark.exists());self.assertEqual(run.stdout,b'')
    def test_cap_and_scope(self):
        q=fixture();s=q['explanation']['impact']
        s['children']=[{'cid':i,'ref':'a'} for i in range(16)]
        for side in ('before','after'):
            s[side]['bridges']=[{'bid':i,'k':'a','target':1} for i in range(128)]
            s[side]['parents']=[{'k':1,'pid':'P1'}]
        v=redigest(q);r=M.audit(v)
        self.assertEqual(r['compared_count'],16)
        self.assertEqual(sum(c['edges']['counts']['before'] for c in r['children']),2048)
        s['children'].append({'cid':16,'ref':'a'})
        with self.assertRaises(ValueError):redigest(q)
        q=fixture();q['explanation']['impact']['children'].append({'cid':'outside','ref':'missing'})
        r=M.audit(redigest(q));self.assertEqual(r['outside_candidate_scope_count'],1)
if __name__=='__main__':unittest.main()
