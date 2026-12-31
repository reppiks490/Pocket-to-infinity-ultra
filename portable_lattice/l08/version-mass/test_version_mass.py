"""Independent typed mass oracle, exact synthetic only."""
import copy,itertools,json,pathlib,random,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
def ident(x):
    t=type(x)
    if t is bool:return ('boolean',x)
    if t is int:return ('integer',x)
    if t is float:return ('real',0.0 if x==0 else x)
    return ('string',x)
def tag(x):
    t,v=x
    return {'type':t,'value':str(v) if t=='integer' else v}
def edge(a,b,v):return {'source':a,'target':b,'version':v}
def spec(sources,targets,before,after,counts,mode='many_to_one'):
    return dict(source_vocab=list(sources),target_vocab=list(targets),before_version='v1',after_version='v2',cardinality=mode,
        edges=[edge(a,b,'v1') for a,b in zip(sources,before)]+[edge(a,b,'v2') for a,b in zip(sources,after)],
        counts=[{'category':a,'count':n} for a,n in zip(sources,counts)])
def fixture():
    return spec([False,0,0.0,"0"],[True,1,1.0],[True,1,1.0,True],[1,True,1.0,True],[2,3,5,0])
def oracle(req):
    # Explicitly keyed counts, no row-order dependence.
    sources={ident(r['category']):r['count'] for r in req['counts']}
    mappings=[{ident(r['source']):ident(r['target']) for r in req['edges'] if r['version']==v} for v in (req['before_version'],req['after_version'])]
    targets=[ident(x) for x in req['target_vocab']]
    matrix={}
    totals=[dict.fromkeys(targets,0),dict.fromkeys(targets,0)]
    stable=0
    for a,n in sources.items():
        b,c=mappings[0][a],mappings[1][a]
        totals[0][b]+=n;totals[1][c]+=n
        matrix[b,c]=matrix.get((b,c),0)+n
        if b==c:stable+=n
    groups=[]
    for m in mappings:
        groups.append({b:sorted(a for a in sources if m[a]==b) for b in targets if sum(m[a]==b for a in sources)>1})
    return stable,sum(sources.values())-stable,matrix,totals,groups
class MassTests(unittest.TestCase):
    def setUp(self):
        import version_mass
        self.m=version_mass
    def verify(self,req):
        r=self.m.reconcile(req)
        stable,moved,matrix,totals,groups=oracle(req)
        self.assertEqual(r['stable_mass'],stable);self.assertEqual(r['moved_mass'],moved)
        self.assertEqual(r['total_mass'],stable+moved)
        self.assertEqual(r['relocation_matrix'],[{'before_target':tag(b),'after_target':tag(c),'mass':n} for (b,c),n in sorted(matrix.items())])
        self.assertEqual(r['target_totals'],[{'target':tag(t),'before':totals[0][t],'after':totals[1][t],'delta':totals[1][t]-totals[0][t]} for t in sorted(totals[0])])
        for key,g in zip(('before','after'),groups):
            self.assertEqual(r[key+'_collisions'],[{'target':tag(b),'sources':[tag(a) for a in xs],'mass':totals[0 if key=='before' else 1][b]} for b,xs in sorted(g.items())])
            self.assertEqual(r[key+'_invertible'],not g)
        weights={ident(q['category']):q['count'] for q in req['counts']}
        before={ident(e['source']):ident(e['target']) for e in req['edges'] if e['version']==req['before_version']}
        after={ident(e['source']):ident(e['target']) for e in req['edges'] if e['version']==req['after_version']}
        self.assertEqual(r['source_moves'],[dict(source=tag(a),before_target=tag(before[a]),after_target=tag(after[a]),count=weights[a],moved=before[a]!=after[a]) for a in sorted(weights)])
        self.assertEqual(r['stable_source_count'],sum(before[a]==after[a] for a in weights))
        self.assertEqual(r['moved_source_count'],sum(before[a]!=after[a] for a in weights))
        splits={b:sorted({after[a] for a in weights if before[a]==b}) for b in set(before.values())}
        merges={c:sorted({before[a] for a in weights if after[a]==c}) for c in set(after.values())}
        self.assertEqual(r['relocation_before_splits'],[dict(before_target=tag(b),after_targets=[tag(c) for c in cs]) for b,cs in sorted(splits.items()) if len(cs)>1])
        self.assertEqual(r['relocation_after_merges'],[dict(after_target=tag(c),before_targets=[tag(b) for b in bs]) for c,bs in sorted(merges.items()) if len(bs)>1])
        self.assertEqual(sum(x['mass'] for x in r['relocation_matrix']),r['total_mass'])
        self.assertEqual(sum(x['before'] for x in r['target_totals']),r['total_mass'])
        self.assertEqual(sum(x['after'] for x in r['target_totals']),r['total_mass'])
        self.assertEqual(sum(x['delta'] for x in r['target_totals']),0)
        return r
    def test_falsifier_distinct_types_and_moved_destinations(self):
        r=self.verify(fixture())
        self.assertEqual((r['total_mass'],r['stable_mass'],r['moved_mass']),(10,5,5))
        self.assertFalse(r['before_invertible']);self.assertFalse(r['after_invertible'])
        self.assertEqual(len(r['relocation_matrix']),4)
    def test_real_signed_zero_and_untyped_zero_distinct(self):
        req=spec([-0.0,0,False],[0.0,0],[-0.0,0,0],[-0.0,0.0,0],[5,2,0])
        r=self.verify(req)
        self.assertEqual((r['stable_mass'],r['moved_mass']),(5,2))
        self.assertEqual(r['source_moves'][0]['source'],tag(('boolean',False)))
        self.assertEqual(r['source_moves'][2]['source'],tag(('real',0.0)))
        self.assertNotIn('-0.0',json.dumps(r))
        req['source_vocab'].append(0.0)
        with self.assertRaises(ValueError):self.m.reconcile(req)
    def test_zero_mass_merger_still_structural_noninvertibility(self):
        r=self.verify(spec(['a','b','c'],['x','y'],['x','x','y'],['x','y','y'],[0,0,0]))
        self.assertEqual(r['total_mass'],0);self.assertFalse(r['before_invertible']);self.assertFalse(r['after_invertible'])
        self.assertEqual(len(r['relocation_matrix']),3)
    def test_bijective(self):
        r=self.verify(spec(['a','b'],[False,0],[False,0],[0,False],[4,7],'one_to_one'))
        self.assertTrue(r['before_invertible']);self.assertTrue(r['after_invertible'])
        self.assertEqual(r['moved_mass'],11)
    def test_exhaustive_small(self):
        sources=['a','b','c'];targets=['x','y']
        maps=[m for m in itertools.product(targets,repeat=3) if set(m)==set(targets)]
        for b,a,counts in itertools.product(maps,maps,itertools.product((0,1),repeat=3)):
            self.verify(spec(sources,targets,b,a,counts))
    def test_seeded_and_permutation(self):
        rng=random.Random(883)
        for _ in range(100):
            src=list(range(6));dst=[False,0,0.0,'0']
            b=list(dst)+rng.choices(dst,k=2);a=list(dst)+rng.choices(dst,k=2)
            rng.shuffle(a);rng.shuffle(b)
            req=spec(src,dst,b,a,[rng.randrange(20) for _ in src])
            result=self.verify(req);q=copy.deepcopy(req)
            for k in ('source_vocab','target_vocab','edges','counts'):rng.shuffle(q[k])
            self.assertEqual(result,self.m.reconcile(q))
    def test_refusal_unallocated_and_mapping_invalid(self):
        base=fixture();bad=[]
        for x in [None,-1,True,1.0,self.m.MAX_COUNT+1]:
            q=copy.deepcopy(base);q['counts'][0]['count']=x;bad.append(q)
        for change in ['missing','duplicate','unknown','null','third','conflict','duplicate_edge','unknown_edge','uncovered','one_to_one','same_version','absent_after']:
            q=copy.deepcopy(base)
            if change=='missing':q['counts'].pop()
            elif change=='duplicate':q['counts'].append(copy.deepcopy(q['counts'][0]))
            elif change=='unknown':q['counts'][0]['category']='unknown'
            elif change=='null':q['counts'][0]['category']=None
            elif change=='third':q['edges'].append(edge(False,True,'v3'))
            elif change=='conflict':q['edges'].append(edge(False,1,'v1'))
            elif change=='duplicate_edge':q['edges'].append(copy.deepcopy(q['edges'][0]))
            elif change=='absent_after':q['edges']=[e for e in q['edges'] if e['version']=='v1']
            elif change=='unknown_edge':q['edges'][0]['target']='unknown'
            elif change=='uncovered':q['target_vocab'].append('unallocated')
            elif change=='one_to_one':q['cardinality']='one_to_one'
            else:q['after_version']=q['before_version']
            bad.append(q)
        for q in bad:
            with self.subTest(q=q),self.assertRaises(ValueError):self.m.reconcile(q)
    def test_caps_large_exact_mass(self):
        n=self.m.MAX_COUNT
        r=self.verify(spec(['a','b'],['x'],['x','x'],['x','x'],[n,n]))
        self.assertEqual(r['total_mass'],2*n)
        q=fixture();q['source_vocab']=list(range(self.m.MAX_CATEGORIES+1))
        with self.assertRaises(ValueError):self.m.reconcile(q)
        q=fixture();q['edges']=q['edges']*(self.m.MAX_EDGES+1)
        with self.assertRaises(ValueError):self.m.reconcile(q)
    def test_dependency_refusal_before_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp);child=p/'version-mass';child.mkdir()
            (child/'version_mass.py').write_bytes((HERE/'version_mass.py').read_bytes())
            (p/'crosswalk.py').write_bytes((HERE.parent/'crosswalk.py').read_bytes()+b'\nimport pathlib\npathlib.Path(__file__).with_name("marker").write_text("synthetic")\n')
            run=subprocess.run([sys.executable,'-B',str(child/'version_mass.py')],input=self.m.encode(fixture()),capture_output=True)
            self.assertEqual((run.returncode,run.stdout),(2,b''));self.assertFalse((p/'marker').exists())
    def test_cli_and_623_lexical_refusal(self):
        cmd=[sys.executable,'-B',str(HERE/'version_mass.py')]
        good=subprocess.run(cmd,input=self.m.encode(fixture()),capture_output=True)
        self.assertEqual(good.returncode,0);self.assertEqual(good.stdout,self.m.encode(self.m.reconcile(fixture()))+b'\n')
        q=spec([1.0],['x'],['x'],['x'],[1],'one_to_one');raw=self.m.encode(q)
        cap=raw.replace(b'1.0',b'1.'+b'0'*618)
        good_cap=subprocess.run(cmd,input=cap,capture_output=True)
        self.assertEqual(good_cap.returncode,0);self.assertEqual(good_cap.stdout,self.m.encode(self.m.reconcile(q))+b'\n')
        long=raw.replace(b'1.0',b'1.'+b'0'*621)
        over=raw.replace(b'1.0',b'1.'+b'0'*619)
        self.assertNotEqual(raw,long)
        for invalid in [long,over,b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b' '*(self.m.MAX_INPUT_BYTES+1)]:
            p=subprocess.run(cmd,input=invalid,capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b''));self.assertEqual(p.stderr,b'{"error":{"code":"INVALID_INPUT"}}\n')
if __name__=='__main__':unittest.main()
