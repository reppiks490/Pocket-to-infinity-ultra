"""Independent wave-assignment Cartesian Fraction oracle; actual B receipts."""
import copy,hashlib,itertools,json,random,subprocess,sys,unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];CLI=HERE/'multi_metric.py';B=ROOT/'portable_lattice/l10/joint-feasibility/joint_feasibility.py'
def canon(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=60)
def row(id,eligibility,invited,response_status):return dict(id=id,eligibility=eligibility,invited=invited,response_status=response_status)
def spec(rows1=None,rows2=None,shared=None):
    base=[row('private-complete','eligible',True,'complete'),row('private-none','eligible',True,'none'),row('private-partial','unknown',True,'partial')]
    a=copy.deepcopy(base if rows1 is None else rows1);b=copy.deepcopy(base if rows2 is None else rows2)
    return dict(roster_ids=sorted({v['id'] for v in a+b}),waves=[dict(wave_id='before',records=a),dict(wave_id='after',records=b)],shared_unknown_ids=['private-partial'] if shared is None else shared)
def constraints(metric,target,value,op='=='):return dict(metric=metric,constraints=[dict(target=target,op=op,value=value)])
def bind(s,groups=None):
    g=[constraints('eligible_complete','before_rate','1/2'),constraints('eligible_nonexcluded_recorded_response','after_rate','2/3')] if groups is None else groups
    out=[]
    for m in g:
        p=call(B,dict(coupled_request=s,**m));assert p.returncode==0 and not p.stderr,p.stderr
        out.append(dict(m,receipt_sha256=sha(p.stdout)))
    return dict(coupled_request=s,metrics=out)
def run(q):
    p=call(CLI,q);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr);return json.loads(p.stdout)
def direct(q,r):
    s=q['coupled_request'];waves=s['waves'];shared=set(s['shared_unknown_ids'])
    u=[sorted(x['id'] for x in w['records'] if x['eligibility']=='unknown') for w in waves]
    vectors=Counter();metrics=q['metrics']
    for a in itertools.product((False,True),repeat=len(u[0])):
        left=dict(zip(u[0],a))
        for b in itertools.product((False,True),repeat=len(u[1])):
            right=dict(zip(u[1],b))
            if any(left[i]!=right[i] for i in shared):continue
            p=[]
            for m in metrics:
                name=m['metric'];vals=[]
                for w,assignment in zip(waves,[left,right]):
                    eligible=[v for v in w['records'] if v['eligibility']=='eligible' or v['eligibility']=='unknown' and assignment[v['id']]]
                    if name.startswith('invited_'):eligible=[v for v in eligible if v['invited']]
                    response={'complete'} if name.endswith('_complete') else {'complete','partial'}
                    vals.extend([sum(v['invited'] and v['response_status'] in response for v in eligible),len(eligible)])
                p+=vals
            vectors[tuple(p)]+=1
    counts=Counter();group_sat=[0,0];group_def=[0,0];group_common=[0,0];thresholds=[[0]*len(m['constraints']) for m in metrics]
    joint=defined=0
    for k,v in vectors.items():
        pattern=tuple(k[i]>0 for i in (1,3,5,7));counts[pattern]+=v
        d=[pattern[0] and pattern[1],pattern[2] and pattern[3]]
        all_d=all(d);defined+=v if all_d else 0
        sat=[]
        for i,m in enumerate(metrics):
            group_def[i]+=v if d[i] else 0
            if not d[i]:sat.append(None);continue
            a=Fraction(k[4*i],k[4*i+1]);b=Fraction(k[4*i+2],k[4*i+3]);vals={'before_rate':a,'after_rate':b,'change':b-a}
            tests=[]
            for j,c in enumerate(m['constraints']):
                x,y=vals[c['target']],Fraction(c['value']);op=c['op'];yes={'<':x<y,'<=':x<=y,'==':x==y,'>=':x>=y,'>':x>y}[op]
                thresholds[i][j]+=v if yes else 0;tests.append(yes)
            sat.append(all(tests));group_sat[i]+=v if sat[i] else 0;group_common[i]+=v if all_d and sat[i] else 0
        joint+=v if all_d and all(sat) else 0
    assert r['assignment_count']==sum(vectors.values()) and r['all_metrics_defined_assignment_count']==defined and r['joint_satisfying_assignment_count']==joint
    assert r['undefined_assignment_count']==sum(vectors.values())-defined
    assert r['classification']==('feasible' if joint else 'infeasible' if defined else 'undefined_only')
    actual=Counter({tuple(n for pair in x['metric_wave_counts'] for n in pair):x['assignment_count'] for x in r['joint_vectors']})
    assert actual==vectors
    for x in r['joint_vectors']:
        states=[]
        for i,pair in enumerate(x['metric_wave_counts']):
            n,d,nn,dd=pair;a=Fraction(n,d) if d else None;b=Fraction(nn,dd) if dd else None
            expected=[None if v is None else str(v) for v in (a,b,b-a if a is not None and b is not None else None)]
            assert x['metric_rates'][i]==expected
            states.append(d>0 and dd>0)
        assert (x['conjunction_satisfied'] is None)==(not all(states))
    assert {tuple(x['denominator_positive']):x['assignment_count'] for x in r['undefined_patterns']}==counts
    for i,m in enumerate(r['metric_results']):
        assert m['both_defined_assignment_count']==group_def[i] and m['satisfying_assignment_count']==group_sat[i] and m['satisfying_all_metrics_defined_assignment_count']==group_common[i]
        assert [x['satisfying_assignment_count'] for x in m['constraint_results']]==thresholds[i]
    assert r['each_metric_group_individually_attainable_among_all_defined_but_jointly_impossible']==bool(defined and not joint and all(group_common))
class Test(unittest.TestCase):
    def test_metric_falsifier_shared_vs_uncoupled(self):
        q=bind(spec());r=run(q);direct(q,r)
        self.assertEqual(r['classification'],'infeasible');self.assertTrue(r['each_metric_group_individually_attainable_among_all_defined_but_jointly_impossible'])
        q=bind(spec(shared=[]));r=run(q);direct(q,r);self.assertEqual(r['joint_satisfying_assignment_count'],1)
    def test_metric_specific_undefined_pattern(self):
        rows=[row('k','eligible',False,'none'),row('u','unknown',True,'partial')]
        q=bind(spec(rows,rows,['u']),[constraints('eligible_complete','before_rate','0'),constraints('invited_eligible_nonexcluded_recorded_response','after_rate','1')])
        r=run(q);direct(q,r);self.assertEqual(r['undefined_assignment_count'],1)
        self.assertEqual(r['metric_results'][0]['both_defined_assignment_count'],2);self.assertEqual(r['metric_results'][1]['both_defined_assignment_count'],1)
    def test_undefined_only_not_failed(self):
        q=bind(spec([],[],[]));r=run(q);direct(q,r);self.assertEqual(r['classification'],'undefined_only')
    def test_actual_two_B_receipts_no_ids(self):
        q=bind(spec());r=run(q);direct(q,r)
        for m,g in zip(r['metric_results'],q['metrics']):
            z=call(B,dict(coupled_request=q['coupled_request'],metric=g['metric'],constraints=g['constraints']))
            self.assertEqual(z.returncode,0);self.assertEqual(m['b_stdout_sha256'],sha(z.stdout))
        self.assertNotIn('private-partial',json.dumps(r));self.assertNotIn('unknown_assignments',json.dumps(r))
    def test_eight_constraints_per_metric_max_variables(self):
        rows=[row('k','eligible',True,'complete')]+[row('u'+str(i),'unknown',True,'partial') for i in range(12)]
        s=spec(rows,rows,['u'+str(i) for i in range(12)])
        g=[constraints('eligible_complete','before_rate','1'),constraints('eligible_nonexcluded_recorded_response','after_rate','1')]
        for m in g:m['constraints']*=8
        r=run(bind(s,g));self.assertEqual(r['assignment_count'],4096);self.assertEqual(r['joint_satisfying_assignment_count'],1)
    def test_seeded_cartesian_oracle(self):
        rng=random.Random(91)
        names=['eligible_complete','eligible_nonexcluded_recorded_response','invited_eligible_complete','invited_eligible_nonexcluded_recorded_response']
        for _ in range(20):
            a=[];b=[]
            for i in range(3):
                for w in (a,b):
                    elig=rng.choice(['eligible','unknown','ineligible']);inv=rng.choice([True,False]);status=rng.choice(['none','partial','complete']) if elig!='ineligible' and inv else 'none'
                    w.append(row(str(i),elig,inv,status))
            u=set(x['id'] for x in a if x['eligibility']=='unknown')&set(x['id'] for x in b if x['eligibility']=='unknown')
            g=[constraints(m,rng.choice(['before_rate','after_rate','change']),rng.choice(['0','1/2','-1/3']),rng.choice(['==','>=','<'])) for m in rng.sample(names,2)]
            q=bind(spec(a,b,sorted(u) if rng.randrange(2) else []),g);direct(q,run(q))
    def test_stale_digest_and_changed_request(self):
        q=bind(spec())
        for i in range(2):
            x=copy.deepcopy(q);x['metrics'][i]['receipt_sha256']='0'*64;r=call(CLI,x);self.assertEqual((r.returncode,r.stdout),(2,b''))
        x=copy.deepcopy(q);x['coupled_request']['shared_unknown_ids']=[];r=call(CLI,x);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_refusals(self):
        q=bind(spec());bad=[dict(q,metrics=[]),dict(q,metrics=[q['metrics'][0],q['metrics'][0]]),dict(q,x=1)]
        for k,v in [('metric','other'),('receipt_sha256','ABC'),('constraints',[])]:
            x=copy.deepcopy(q);x['metrics'][0][k]=v;bad.append(x)
        for b in bad:
            r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
        for b in [b'{"x":1.0}',b'{"x":-0}',b'{"metrics":[],"metrics":[]}',b'\xff',b' '*(1048576+1)]:
            r=call(CLI,raw=b);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_pin_tamper_and_missing_all_four(self):
        import tempfile,shutil
        q=bind(spec())
        paths=('portable_lattice/l10/survey_flow.py','portable_lattice/l10/bounds/eligibility_bounds.py','portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py','portable_lattice/l10/joint-feasibility/joint_feasibility.py')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True);shutil.copyfile(CLI,entry)
            for f in paths:
                d=root/f;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,d)
            for f in paths:
                d=root/f;b=d.read_bytes();marker=root/'ran'
                payload=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()
                d.write_bytes(payload+b' '*(len(b)-len(payload)))
                r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'));self.assertFalse(marker.exists())
                d.unlink();r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
                d.write_bytes(b)
            self.assertEqual(call(entry,q).stdout,call(CLI,q).stdout)
    def test_receipt_digest_includes_lf_and_metric_identity(self):
        q=bind(spec())
        for i in range(2):
            x=copy.deepcopy(q);g=x['metrics'][i]
            r=call(B,dict(coupled_request=x['coupled_request'],metric=g['metric'],constraints=g['constraints']))
            self.assertEqual(r.stdout,canon(json.loads(r.stdout))+b'\n')
            g['receipt_sha256']=sha(r.stdout[:-1]);p=call(CLI,x);self.assertEqual((p.returncode,p.stdout),(2,b''))
        x=copy.deepcopy(q);x['metrics'][0]['receipt_sha256'],x['metrics'][1]['receipt_sha256']=x['metrics'][1]['receipt_sha256'],x['metrics'][0]['receipt_sha256']
        r=call(CLI,x);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_defined_own_but_no_common_defined(self):
        rows=[row('eligible-uninvited','eligible',False,'none')]
        q=bind(spec(rows,rows,[]),[constraints('eligible_complete','before_rate','0'),constraints('invited_eligible_complete','before_rate','0')])
        r=run(q);direct(q,r);self.assertEqual(r['classification'],'undefined_only')
        self.assertEqual(r['metric_results'][0]['satisfying_assignment_count'],1);self.assertEqual(r['metric_results'][0]['satisfying_all_metrics_defined_assignment_count'],0)
if __name__=='__main__':unittest.main()
