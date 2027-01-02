"""Independent full completion vector and threshold oracle."""
import copy,hashlib,itertools,json,random,subprocess,sys,unittest
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'cross_horizon.py';B=ROOT/'portable_lattice/l12/coupled-retention/coupled_retention.py'
def req(ids=('synthetic-id',),waves=('w1','w2'),records=(),groups=None,targets=None):
    g=[{'group_id':'explicit','cells':[{'id':ids[0],'wave':w} for w in waves]}] if groups is None else groups
    t=[dict(wave=waves[0],mode='repeat',measure='observed_count',op='==',value='1'),dict(wave=waves[-1],mode='repeat',measure='eligible_count',op='==',value='0')] if targets is None else targets
    return dict(coupled_request=dict(panel=dict(baseline_roster=list(ids),later_waves=list(waves),selected_waves=list(waves),records=list(records)),equality_groups=g),targets=t)
def canon(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
def call(q=None,raw=None,path=CLI):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=90)
def run(q):
    r=call(q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout)
def direct(q,r):
    c=q['coupled_request'];p=c['panel'];ids=p['baseline_roster'];waves=p['selected_waves'];targets=q['targets']
    known={(x['id'],x['wave']):('O' if x['observed'] else 'M' if x['eligible'] else 'I') for x in p['records']}
    unknown=[(i,w) for i in ids for w in waves if (i,w) not in known]
    # Independent Cartesian oracle enumerates raw three state permutations then
    # direct set-based equality; derives counts via Python sets of IDs.
    vectors={};all_support=[set() for t in targets];coupled_support=[set() for t in targets];valid=0
    for values in itertools.product(['I','M','O'],repeat=len(unknown)):
        state=known|dict(zip(unknown,values))
        possible=all(len({state[x['id'],x['wave']] in ('O','M') for x in g['cells']})==1 for g in c['equality_groups'])
        vector=[]
        for i,t in enumerate(targets):
            k=waves.index(t['wave']);prefix=waves[:k+1];mode=t['mode']
            obs_sets=[{x for x in ids if state[x,w]=='O'} for w in prefix]
            elig_sets=[{x for x in ids if state[x,w] in ('O','M')} for w in prefix]
            if mode=='repeat':a,b=obs_sets[-1],elig_sets[-1]
            elif mode=='by_horizon':a,b=set.union(*obs_sets),set.union(*elig_sets)
            else:a,b=set.intersection(*obs_sets),set.intersection(*elig_sets)
            pair=(len(a),len(b));vector.append(pair);all_support[i].add(pair)
            if possible:coupled_support[i].add(pair)
        if possible:
            valid+=1;k=tuple(vector);vectors[k]=vectors.get(k,0)+1
    assert r['independent_completion_count']==3**len(unknown) and r['coupled_completion_count']==valid
    expected=[(tuple(tuple(x) for x in e['observed_eligible_pairs']),e['completion_count']) for e in r['joint_vectors']]
    assert expected==sorted(vectors.items())
    per=[[0,0,0] for t in targets];defined=joint=0
    for e in r['joint_vectors']:
        pair=e['observed_eligible_pairs'];count=e['completion_count'];vals=[];states=[]
        for j,(t,(n,d)) in enumerate(zip(targets,pair)):
            x=Fraction(n,d) if t['measure']=='eligible_ratio' and d else None if t['measure']=='eligible_ratio' else Fraction(n if t['measure']=='observed_count' else d)
            vals.append(None if x is None else str(x))
            y=Fraction(t['value']);op=t['op']
            yes=None if x is None else {'==':x==y,'<':x<y,'<=':x<=y,'>':x>y,'>=':x>=y}[op]
            states.append(yes)
            per[j][0]+=count if yes is not None else 0;per[j][1]+=count if yes else 0
        both=all(x is not None for x in states)
        defined+=count if both else 0;joint+=count if both and all(states) else 0
        for j,v in enumerate(states):per[j][2]+=count if both and v else 0
        assert e['target_values']==vals and e['constraint_results']==states
        assert e['conjunction_satisfied']==(all(states) if both else None)
    assert r['all_defined_completion_count']==defined and r['undefined_completion_count']==valid-defined and r['joint_satisfying_completion_count']==joint
    assert r['classification']==('feasible' if joint else 'infeasible' if defined else 'undefined_only')
    for i,t in enumerate(r['target_results']):
        assert t['independent_observed_eligible_support']==[list(x) for x in sorted(all_support[i])]
        assert t['coupled_observed_eligible_support']==[list(x) for x in sorted(coupled_support[i])]
        assert [t['defined_completion_count'],t['satisfying_defined_completion_count'],t['satisfying_all_defined_completion_count']]==per[i]
    assert r['all_individually_attainable_among_all_defined_but_jointly_impossible']==bool(defined and not joint and all(x[2] for x in per))
class Test(unittest.TestCase):
    def test_equality_falsifier_and_uncoupled_counterpart(self):
        q=req();r=run(q);direct(q,r)
        self.assertEqual(r['coupled_completion_count'],5);self.assertEqual(r['classification'],'infeasible')
        self.assertTrue(r['all_individually_attainable_among_all_defined_but_jointly_impossible'])
        q['coupled_request']['equality_groups']=[];r=run(q);direct(q,r);self.assertEqual(r['joint_satisfying_completion_count'],1)
    def test_ratio_undefined_separate_and_zero(self):
        q=req(groups=[],targets=[dict(wave='w1',mode='repeat',measure='eligible_ratio',op='==',value='1'),dict(wave='w2',mode='continuous',measure='eligible_ratio',op='==',value='0')],records=[dict(id='synthetic-id',wave='w2',eligible=True,observed=True)])
        r=run(q);direct(q,r);self.assertEqual(r['undefined_completion_count'],1);self.assertEqual(r['classification'],'infeasible');self.assertTrue(r['all_individually_attainable_among_all_defined_but_jointly_impossible'])
    def test_empty_roster_undefined_only(self):
        q=req(ids=(),groups=[],targets=[dict(wave='w1',mode='repeat',measure='eligible_ratio',op='==',value='0'),dict(wave='w2',mode='continuous',measure='observed_count',op='==',value='0')])
        r=run(q);direct(q,r);self.assertEqual(r['classification'],'undefined_only');self.assertEqual(r['target_results'][1]['defined_completion_count'],1)
    def test_four_targets_and_transitive_groups(self):
        g=[dict(group_id='g1',cells=[dict(id='p',wave='w1'),dict(id='p',wave='w2')]),dict(group_id='g2',cells=[dict(id='p',wave='w2'),dict(id='q',wave='w2')])]
        t=[dict(wave=w,mode=m,measure='eligible_ratio' if m=='by_horizon' else 'eligible_count',op='>=',value='0') for w,m in [('w1','repeat'),('w2','repeat'),('w1','by_horizon'),('w2','continuous')]]
        q=req(ids=['p','q'],groups=g,targets=t);direct(q,run(q))
    def test_seeded_independent_vectors(self):
        rng=random.Random(42)
        for _ in range(25):
            ids=['a','b'];waves=['w1','w2'];records=[]
            for i,w in itertools.product(ids,waves):
                x=rng.choice('UOMI')
                if x!='U':records.append(dict(id=i,wave=w,eligible=x!='I',observed=x=='O'))
            unknown=[dict(id=i,wave=w) for i,w in itertools.product(ids,waves) if all(r['id']!=i or r['wave']!=w for r in records)]
            groups=[dict(group_id='g',cells=unknown[:2])] if len(unknown)>=2 and rng.randrange(2) else []
            t=[dict(wave=w,mode=rng.choice(['repeat','by_horizon','continuous']),measure=rng.choice(['observed_count','eligible_count','eligible_ratio']),op=rng.choice(['==','<','>=']),value='0' if rng.randrange(2) else '1') for w in waves]
            q=req(ids,waves,records,groups,t);direct(q,run(q))
    def test_eight_unknown_exact_boundary(self):
        q=req(ids=['a','b','c','d'],groups=[])
        r=run(q);direct(q,r);self.assertEqual(r['coupled_completion_count'],6561)
    def test_actual_B_receipt_and_no_raw_ids(self):
        q=req();r=run(q);p=call(q['coupled_request'],path=B);self.assertEqual(p.returncode,0)
        self.assertEqual(r['coupled_retention_stdout_sha256'],hashlib.sha256(p.stdout).hexdigest());self.assertNotIn('synthetic-id',json.dumps(r));self.assertNotIn('completion":',json.dumps(r))
    def test_refusals(self):
        q=req()
        bad=[dict(q,targets=[]),dict(q,targets=[q['targets'][0],q['targets'][0]]),dict(q,targets=q['targets']+[dict(wave='x',mode='repeat',measure='eligible_count',op='==',value='0')]),dict(q,x=1)]
        for k,v in [('measure','unknown'),('value','1/2'),('op','!='),('value','1.0'),('value','01'),('value','1000000001')]:
            b=copy.deepcopy(q);b['targets'][0][k]=v;bad.append(b)
        bad.append(req(ids=['a','b','c'],waves=['w1','w2','w3'],groups=[]))
        for b in bad:
            r=call(b);self.assertEqual((r.returncode,r.stdout),(2,b''))
        for b in [b'{"x":1.0}',b'{"x":-0}',b'{"coupled_request":{},"coupled_request":{}}',b'\xff',b' '*(524288+1)]:
            r=call(raw=b);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_pin_tamper_and_missing_each(self):
        import tempfile,shutil
        q=req()
        paths=('portable_lattice/l12/attrition.py','portable_lattice/l12/roster-retention-bounds/retention_bounds.py','portable_lattice/l12/coupled-retention/coupled_retention.py')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry)
            for f in paths:
                d=root/f;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,d)
            for f in paths:
                d=root/f;b=d.read_bytes();marker=root/'ran'
                payload=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()
                d.write_bytes(payload+b' '*(len(b)-len(payload)))
                r=call(q,path=entry);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
                d.unlink();r=call(q,path=entry);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
                d.write_bytes(b)
            self.assertEqual(call(q,path=entry).stdout,call(q).stdout)
    def test_own_defined_vs_all_defined_marginals(self):
        q=req(groups=[],targets=[dict(wave=w,mode='repeat',measure='eligible_ratio',op='==',value='1') for w in ('w1','w2')])
        r=run(q);direct(q,r);self.assertEqual(r['all_defined_completion_count'],4)
        for t in r['target_results']:
            self.assertEqual(t['defined_completion_count'],6)
            self.assertEqual(t['satisfying_defined_completion_count'],3)
            self.assertEqual(t['satisfying_all_defined_completion_count'],2)
    def test_selected_prefix_not_unselected_wave(self):
        q=req(groups=[],targets=[dict(wave='w1',mode='repeat',measure='observed_count',op='>=',value='0'),dict(wave='w3',mode='continuous',measure='eligible_count',op='==',value='1')],waves=['w1','w2','w3'],records=[dict(id='synthetic-id',wave='w2',eligible=False,observed=False)])
        q['coupled_request']['panel']['selected_waves']=['w1','w3']
        r=run(q);direct(q,r);self.assertEqual(r['unknown_cell_count'],2);self.assertEqual(r['joint_satisfying_completion_count'],4)
if __name__=='__main__':unittest.main()
