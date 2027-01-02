"""Independent exhaustive integer feasible-set and attainable endpoint witnesses."""
import copy,itertools,json,pathlib,random,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
def ident(v):
    t=type(v);return ({bool:'boolean',int:'integer',float:'real',str:'string'}[t],0.0 if t is float and v==0 else v)
def tag(k):
    t,v=k;return {'type':t,'value':str(v) if t=='integer' else v}
def spec(src,dst,mapping,totals,bounds):
    return dict(mapping=dict(source_vocab=list(src),target_vocab=list(dst),selected_version='v',cardinality='many_to_one',edges=[dict(source=a,target=b,version='v') for a,b in zip(src,mapping)]),
                target_totals=[dict(category=t,count=n) for t,n in zip(dst,totals)],source_bounds=[dict(category=a,lower=lo,upper=hi) for a,(lo,hi) in zip(src,bounds)])
def fixture():
    return spec([False,0,-0.0,'0'],[True,1],[True,True,1,1],[5,4],[(0,4),(2,4),(1,3),(0,5)])
def oracle(req):
    targets={ident(x['category']):x['count'] for x in req['target_totals']}
    bounds={ident(x['category']):(x['lower'],x['upper']) for x in req['source_bounds']}
    mappings={ident(e['source']):ident(e['target']) for e in req['mapping']['edges']}
    out={}
    for t,total in targets.items():
        keys=sorted(k for k,v in mappings.items() if v==t)
        limits=[bounds[k] for k in keys]
        assignments=[v for v in itertools.product(*(range(lo,hi+1) for lo,hi in limits)) if sum(v)==total]
        out[t]=(total,keys,limits,assignments)
    return out
class BoundsTests(unittest.TestCase):
    def setUp(self):
        import reverse_mass_bounds
        self.m=reverse_mass_bounds
    def verify(self,req):
        r=self.m.audit(req);expected=oracle(req)
        globally=all(a for _,_,_,a in expected.values())
        self.assertEqual(r['globally_feasible'],globally)
        self.assertEqual(r['mapping_structurally_invertible'],all(len(keys)==1 for _,keys,_,_ in expected.values()))
        self.assertEqual(len(r['groups']),len(expected))
        for actual,(t,(total,keys,limits,assignments)) in zip(r['groups'],sorted(expected.items())):
            self.assertEqual(actual['target'],tag(t));self.assertEqual(actual['target_total'],total)
            self.assertEqual(actual['sum_lower'],sum(x[0] for x in limits));self.assertEqual(actual['sum_upper'],sum(x[1] for x in limits))
            self.assertEqual(actual['group_feasible'],bool(assignments))
            self.assertEqual(actual['structural_collision'],len(keys)>1)
            self.assertEqual([x['category'] for x in actual['sources']],[tag(k) for k in keys])
            if not globally:
                self.assertNotIn('baseline_hypothetical_assignment',actual)
                self.assertTrue(all('feasible_lower' not in x and 'feasible_upper' not in x for x in actual['sources']))
                continue
            self.assertIn(tuple(actual['baseline_hypothetical_assignment']),assignments)
            for i,x in enumerate(actual['sources']):
                lo=min(a[i] for a in assignments);hi=max(a[i] for a in assignments)
                self.assertEqual((x['feasible_lower'],x['feasible_upper']),(lo,hi))
                for bound,w in [(lo,x['lower_assignment']),(hi,x['upper_assignment'])]:
                    self.assertIn(tuple(w),assignments);self.assertEqual(w[i],bound)
        return r
    def test_falsifier_typed_many_to_one(self):
        r=self.verify(fixture());self.assertTrue(r['globally_feasible'])
        self.assertEqual([(x['feasible_lower'],x['feasible_upper']) for x in r['groups'][0]['sources']],[(1,3),(2,4)])
        self.assertEqual([(x['feasible_lower'],x['feasible_upper']) for x in r['groups'][1]['sources']],[(1,3),(1,3)])
        self.assertNotIn('-0.0',json.dumps(r))
    def test_exhaustive(self):
        intervals=[(0,0),(0,1),(0,2),(1,1),(1,2),(2,2)]
        for b in itertools.product(intervals,repeat=3):
            for total in range(7):
                self.verify(spec(['a','b','c'],['x'],['x']*3,[total],b))
    def test_seeded_two_targets(self):
        rng=random.Random(882)
        for _ in range(100):
            src=[False,0,0.0,'0'];dst=[True,1];mapping=dst+dst
            rng.shuffle(mapping);bounds=[]
            for _ in src:
                lo=rng.randrange(3);bounds.append((lo,lo+rng.randrange(3)))
            req=spec(src,dst,mapping,[rng.randrange(9),rng.randrange(9)],bounds)
            r=self.verify(req);q=copy.deepcopy(req)
            for key in ('source_vocab','target_vocab','edges'):rng.shuffle(q['mapping'][key])
            rng.shuffle(q['source_bounds']);rng.shuffle(q['target_totals'])
            self.assertEqual(r,self.m.audit(q))
    def test_infeasible_and_zero(self):
        r=self.verify(spec(['a','b','c'],['x','y'],['x','x','y'],[0,5],[(1,2),(0,2),(1,1)]))
        self.assertFalse(r['globally_feasible'])
        self.assertEqual([x['infeasible_reason'] for x in r['groups']],['target_below_sum_lower','target_above_sum_upper'])
        r=self.verify(spec(['a','b'],['x','y'],['x','y'],[1,5],[(0,2),(0,2)]))
        self.assertFalse(r['globally_feasible']);self.assertTrue(r['groups'][0]['group_feasible']);self.assertNotIn('feasible_lower',r['groups'][0]['sources'][0])
        r=self.verify(spec(['a','b'],['x'],['x','x'],[0],[(0,0),(0,4)]))
        self.assertTrue(r['globally_feasible']);self.assertTrue(all(x['feasible_upper']==0 for x in r['groups'][0]['sources']))
    def test_large_exact_integer(self):
        n=self.m.MAX_MASS;r=self.m.audit(spec(['a','b'],['x'],['x','x'],[n],[(0,n),(0,n)]))
        self.assertEqual(r['groups'][0]['sum_upper'],2*n)
        self.assertEqual(r['groups'][0]['sources'][0]['feasible_upper'],n)
        self.assertEqual(sum(r['groups'][0]['sources'][0]['upper_assignment']),n)
    def test_invalid_mapping_and_domains(self):
        q=fixture()
        for change in ['missing_bound','duplicate_bound','unknown_bound','null_bound','missing_total','duplicate_total','unknown_total','null_total','unknown_edge','duplicate_edge','conflict','wrong_cardinality','third_version','signed_zero_duplicate','missing_edge']:
            r=copy.deepcopy(q);m=r['mapping']
            if change=='missing_bound':r['source_bounds'].pop()
            elif change=='duplicate_bound':r['source_bounds'].append(copy.deepcopy(r['source_bounds'][0]))
            elif change=='unknown_bound':r['source_bounds'][0]['category']='unknown'
            elif change=='null_bound':r['source_bounds'][0]['category']=None
            elif change=='missing_total':r['target_totals'].pop()
            elif change=='duplicate_total':r['target_totals'].append(copy.deepcopy(r['target_totals'][0]))
            elif change=='unknown_total':r['target_totals'][0]['category']='unknown'
            elif change=='null_total':r['target_totals'][0]['category']=None
            elif change=='unknown_edge':m['edges'][0]['target']='unknown'
            elif change=='duplicate_edge':m['edges'].append(copy.deepcopy(m['edges'][0]))
            elif change=='conflict':m['edges'].append(dict(source=False,target=1,version='v'))
            elif change=='wrong_cardinality':m['cardinality']='one_to_one'
            elif change=='third_version':m['edges'].append(dict(source=False,target=True,version='other'))
            elif change=='signed_zero_duplicate':m['source_vocab'].append(0.0)
            else:m['edges'].pop()
            with self.subTest(change=change),self.assertRaises(ValueError):self.m.audit(r)
    def test_bounds_and_caps(self):
        q=fixture()
        for k in ('lower','upper'):
            for invalid in (True,1.0,-1,self.m.MAX_MASS+1,None):
                r=copy.deepcopy(q);r['source_bounds'][0][k]=invalid
                with self.assertRaises(ValueError):self.m.audit(r)
        r=copy.deepcopy(q);r['source_bounds'][0].update(lower=5,upper=3)
        with self.assertRaises(ValueError):self.m.audit(r)
        for invalid in (True,1.0,-1,self.m.MAX_MASS+1,None):
            r=copy.deepcopy(q);r['target_totals'][0]['count']=invalid
            with self.assertRaises(ValueError):self.m.audit(r)
        r=copy.deepcopy(q);r['mapping']['source_vocab']=list(range(self.m.MAX_CATEGORIES+1))
        with self.assertRaises(ValueError):self.m.audit(r)
    def test_dependency_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp);sub=p/'reverse-mass-bounds';sub.mkdir()
            (sub/'reverse_mass_bounds.py').write_bytes((HERE/'reverse_mass_bounds.py').read_bytes())
            dep=p/'crosswalk.py';dep.write_bytes((HERE.parent/'crosswalk.py').read_bytes()+b'\nimport pathlib\npathlib.Path(__file__).with_name("marker").write_text("synthetic")\n')
            r=subprocess.run([sys.executable,'-B',str(sub/'reverse_mass_bounds.py')],input=self.m.encode(fixture()),capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b''));self.assertFalse((p/'marker').exists())
    def test_cli_and_lexical(self):
        cmd=[sys.executable,'-B',str(HERE/'reverse_mass_bounds.py')]
        for q in (fixture(),spec(['a'],['x'],['x'],[3],[(0,2)])):
            p=subprocess.run(cmd,input=self.m.encode(q),capture_output=True)
            self.assertEqual(p.returncode,0);self.assertEqual(p.stdout,self.m.encode(self.m.audit(q))+b'\n')
        q=spec([1.0],['x'],['x'],[0],[(0,0)]);raw=self.m.encode(q)
        cap=raw.replace(b'1.0',b'1.'+b'0'*618)
        p=subprocess.run(cmd,input=cap,capture_output=True);self.assertEqual(p.returncode,0)
        for raw in [raw.replace(b'1.0',b'1.'+b'0'*619),raw.replace(b'1.0',b'1.'+b'0'*621),b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}',b' '*(self.m.MAX_INPUT_BYTES+1)]:
            p=subprocess.run(cmd,input=raw,capture_output=True);self.assertEqual((p.returncode,p.stdout),(2,b''))
if __name__=='__main__':unittest.main()
