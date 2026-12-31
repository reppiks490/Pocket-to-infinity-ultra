"""Independent per-wave common binary completion and projection oracle."""
import copy,hashlib,itertools,json,random,subprocess,sys,unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];CLI=HERE/'slice_e2.py'
SB=ROOT/'portable_lattice/l10/joint-feasibility/joint_feasibility.py';SC=ROOT/'portable_lattice/l10/multi-metric-joint/multi_metric.py'
PC=ROOT/'portable_lattice/l12/cross-horizon-joint/cross_horizon.py'
def canon(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def call(path,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canon(q) if raw is None else raw,capture_output=True,timeout=90)
def invoke(path,q):
    p=call(path,q);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr);return json.loads(p.stdout),sha(p.stdout)
def row(i,e,inv,s):return dict(id=i,eligibility=e,invited=inv,response_status=s)
def spec(rows1=None,rows2=None,shared=None):
    a=[row('secret-complete','eligible',True,'complete'),row('secret-none','eligible',True,'none'),row('secret-partial','unknown',True,'partial')]
    before=copy.deepcopy(a if rows1 is None else rows1);after=copy.deepcopy(a if rows2 is None else rows2)
    return dict(roster_ids=sorted({x['id'] for x in before+after}),waves=[dict(wave_id='w1',records=before),dict(wave_id='w2',records=after)],shared_unknown_ids=['secret-partial'] if shared is None else shared)
def metric(m,target,v,op='=='):return dict(metric=m,constraints=[dict(target=target,op=op,value=v)])
def tgt(w,measure,v,mode='repeat',op='=='):return dict(wave=w,mode=mode,measure=measure,op=op,value=v)
def survey(s,groups=None):
    gs=groups if groups is not None else [metric('eligible_complete','before_rate','1/3'),metric('eligible_nonexcluded_recorded_response','after_rate','2/3')]
    out=[]
    for g in gs:
        _,h=invoke(SB,dict(coupled_request=s,**g));out.append(dict(g,receipt_sha256=h))
    return dict(coupled_request=s,metrics=out)
def panel(s,targets=None):
    records=[];waves=[w['wave_id'] for w in s['waves']]
    for w in s['waves']:
        for r in w['records']:
            if r['eligibility']=='unknown':continue
            elig=r['eligibility']=='eligible';obs=elig and r['invited'] and r['response_status'] in ('complete','partial')
            records.append(dict(id=r['id'],wave=w['wave_id'],eligible=elig,observed=obs))
    groups=[dict(group_id='g'+str(k),cells=[dict(id=i,wave=w) for w in waves]) for k,i in enumerate(s['shared_unknown_ids'])]
    return dict(coupled_request=dict(panel=dict(baseline_roster=list(s['roster_ids']),later_waves=list(waves),selected_waves=list(waves),records=records),equality_groups=groups),
        targets=targets if targets is not None else [tgt('w1','observed_count','1'),tgt('w2','eligible_count','2')])
def binding(s,p):
    _,sh=invoke(SC,s);_,ph=invoke(PC,p)
    return dict(survey_request=s,survey_stdout_sha256=sh,panel_request=p,panel_stdout_sha256=ph,compatibility=dict(mode='eligible_recorded_response_as_panel_observed'))
def run(q):return invoke(CLI,q)[0]
def cmp(x,op,y):return {'<':x<y,'<=':x<=y,'==':x==y,'>=':x>=y,'>':x>y}[op]
def oracle(q,r):
    sq=q['survey_request'];s=sq['coupled_request'];ps=q['panel_request'];waves=s['waves'];ids=s['roster_ids'];shared=set(s['shared_unknown_ids'])
    unknown=[sorted(x['id'] for x in w['records'] if x['eligibility']=='unknown') for w in waves]
    joint=Counter();status=Counter();flags={}
    for a in itertools.product((False,True),repeat=len(unknown[0])):
        aa=dict(zip(unknown[0],a))
        for b in itertools.product((False,True),repeat=len(unknown[1])):
            ab=dict(zip(unknown[1],b))
            if any(aa[i]!=ab[i] for i in shared):continue
            eligible_sets=[];observed_sets=[];complete_sets=[]
            for w,m in zip(waves,[aa,ab]):
                er={x['id'] for x in w['records'] if x['eligibility']=='eligible' or x['eligibility']=='unknown' and m[x['id']]}
                eligible_sets.append(er);observed_sets.append({x['id'] for x in w['records'] if x['id'] in er and x['invited'] and x['response_status'] in ('complete','partial')})
                complete_sets.append({x['id'] for x in w['records'] if x['id'] in er and x['invited'] and x['response_status']=='complete'})
            scount=[];ss=[]
            for g in sq['metrics']:
                name=g['metric'];x=[]
                for j,w in enumerate(waves):
                    observed=complete_sets[j] if name.endswith('_complete') else observed_sets[j]
                    eligible=eligible_sets[j]
                    if name.startswith('invited_'):eligible=eligible&{v['id'] for v in w['records'] if v['invited']}
                    x.extend([len(observed),len(eligible)])
                scount.extend(x);n,d,nn,dd=x
                if not d or not dd:ss.append(None);continue
                vals={'before_rate':Fraction(n,d),'after_rate':Fraction(nn,dd),'change':Fraction(nn,dd)-Fraction(n,d)}
                ss.append(all(cmp(vals[t['target']],t['op'],Fraction(t['value'])) for t in g['constraints']))
            pp=[];pt=[]
            for t in ps['targets']:
                j=[w['wave_id'] for w in waves].index(t['wave']);mode=t['mode']
                if mode=='repeat':o,e=observed_sets[j],eligible_sets[j]
                elif mode=='by_horizon':o,e=set.union(*observed_sets[:j+1]),set.union(*eligible_sets[:j+1])
                else:o,e=set.intersection(*observed_sets[:j+1]),set.intersection(*eligible_sets[:j+1])
                n,d=len(o),len(e);pp.append((n,d));value=Fraction(n) if t['measure']=='observed_count' else Fraction(d) if t['measure']=='eligible_count' else Fraction(n,d) if d else None
                pt.append(None if value is None else cmp(value,t['op'],Fraction(t['value'])))
            sd=all(x is not None for x in ss);pd=all(x is not None for x in pt)
            sy=all(ss) if sd else None;py=all(pt) if pd else None
            key=tuple(scount),tuple(pp)
            joint[key]+=1;status[(sd,pd,sy is True,py is True)]+=1
            flags[key]=(ss,pt,sy,py,bool(sy and py) if sd and pd else None)
    actual=Counter({(tuple(z for p in x['survey_metric_wave_counts'] for z in p),tuple(tuple(p) for p in x['panel_observed_eligible_pairs'])):x['assignment_count'] for x in r['compatible_joint_vectors']})
    assert joint==actual
    for x in r['compatible_joint_vectors']:
        key=tuple(z for p in x['survey_metric_wave_counts'] for z in p),tuple(tuple(p) for p in x['panel_observed_eligible_pairs'])
        assert (x['survey_metric_conjunction_satisfied'],x['panel_target_constraint_results'],x['survey_conjunction_satisfied'],x['panel_conjunction_satisfied'],x['common_conjunction_satisfied'])==flags[key]
    assert r['common_assignment_count']==sum(joint.values())
    assert r['both_defined_count']==sum(n for k,n in status.items() if k[0] and k[1])
    assert r['joint_satisfying_count']==sum(n for k,n in status.items() if all(k))
    assert r['undefined_count']==r['common_assignment_count']-r['both_defined_count']
    assert r['survey_satisfying_common_count']==sum(n for k,n in status.items() if k[2])
    assert r['panel_satisfying_common_count']==sum(n for k,n in status.items() if k[3])
class Test(unittest.TestCase):
    def test_standalone_feasible_joint_incompatible(self):
        s=spec();q=binding(survey(s),panel(s));r=run(q);oracle(q,r)
        self.assertEqual(r['survey_standalone']['classification'],'feasible');self.assertEqual(r['panel_standalone']['classification'],'feasible')
        self.assertEqual(r['joint_satisfying_count'],0);self.assertTrue(r['each_standalone_feasible_but_common_joint_infeasible'])
    def test_positive_matched_control(self):
        s=spec();q=binding(survey(s),panel(s,[tgt('w1','observed_count','2'),tgt('w2','eligible_count','3')]))
        r=run(q);oracle(q,r);self.assertEqual(r['joint_satisfying_count'],1)
    def test_explicit_mapping_strict_refusals(self):
        s=spec();sur=survey(s)
        bad=[]
        p=panel(s);p['coupled_request']['equality_groups']=[];bad.append(binding(sur,p))
        p=panel(s);p['coupled_request']['panel']['records'][0]['observed']=False;bad.append(binding(sur,p))
        p=panel(s);p['coupled_request']['panel']['records'].pop();bad.append(binding(sur,p))
        p=panel(s);p['coupled_request']['panel']['records'].append(dict(id='secret-partial',wave='w1',eligible=True,observed=True));p['coupled_request']['equality_groups']=[];bad.append(binding(sur,p))
        p=panel(s);p['coupled_request']['panel']['baseline_roster'].append('extra');bad.append(binding(sur,p))
        for b in bad:
            r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_missing_survey_row_refuses_not_imputed(self):
        s=spec(shared=[]);s['waves'][1]['records'].pop()
        q=binding(survey(s),panel(s));r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_digest_refusals(self):
        s=spec();q=binding(survey(s),panel(s))
        for k in ('survey_stdout_sha256','panel_stdout_sha256'):
            b=copy.deepcopy(q);b[k]='0'*64;r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
        b=copy.deepcopy(q);b['compatibility']={'mode':'infer'};r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_undefined_models_retained(self):
        s=spec([row('x','eligible',False,'none')],[row('x','eligible',False,'none')],[])
        q=binding(survey(s,[metric('eligible_complete','before_rate','0'),metric('invited_eligible_complete','after_rate','0')]),panel(s,[tgt('w1','eligible_count','1'),tgt('w2','observed_count','0')]))
        r=run(q);oracle(q,r);self.assertEqual(r['undefined_count'],1);self.assertEqual(r['classification'],'undefined_only')
    def test_seeded_independent_common_projection(self):
        rng=random.Random(83)
        for _ in range(5):
            rows=[]
            for w in range(2):
                rows.append([row(str(i),rng.choice(['eligible','unknown','ineligible']),True,'none') for i in range(2)])
            u=set(x['id'] for x in rows[0] if x['eligibility']=='unknown')&set(x['id'] for x in rows[1] if x['eligibility']=='unknown')
            s=spec(rows[0],rows[1],sorted(u))
            q=binding(survey(s,[metric('eligible_complete','before_rate','0'),metric('invited_eligible_nonexcluded_recorded_response','after_rate','0')]),panel(s,[tgt('w1','eligible_count','0',op='>='),tgt('w2','eligible_count','0',mode='continuous',op='>=')]))
            oracle(q,run(q))
    def test_no_raw_ids_and_exact_producers(self):
        s=spec();q=binding(survey(s),panel(s));r=run(q)
        self.assertNotIn('secret-partial',json.dumps(r));self.assertNotIn('unknown_assignments',json.dumps(r));self.assertEqual(r['survey_stdout_sha256'],q['survey_stdout_sha256']);self.assertEqual(r['panel_stdout_sha256'],q['panel_stdout_sha256'])
    def test_eight_unknown_complete_compatible_subset(self):
        rows=[row(str(i),'unknown',True,'partial') for i in range(4)]
        s=spec(rows,rows,[])
        q=binding(survey(s,[metric('eligible_complete','before_rate','0'),metric('eligible_nonexcluded_recorded_response','after_rate','1')]),panel(s,[tgt('w1','eligible_count','0',op='>='),tgt('w2','observed_count','0',op='>=')]))
        r=run(q);oracle(q,r)
        self.assertEqual(r['common_assignment_count'],256);self.assertEqual(r['panel_standalone']['coupled_completion_count'],6561)
        self.assertEqual(r['panel_standalone_completions_outside_compatible_subset'],6305)
    def test_pin_tamper_missing_nine(self):
        import tempfile,shutil
        s=spec();q=binding(survey(s),panel(s))
        paths=('portable_lattice/l10/survey_flow.py','portable_lattice/l10/bounds/eligibility_bounds.py','portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py','portable_lattice/l10/joint-feasibility/joint_feasibility.py','portable_lattice/l10/multi-metric-joint/multi_metric.py','portable_lattice/l12/attrition.py','portable_lattice/l12/roster-retention-bounds/retention_bounds.py','portable_lattice/l12/coupled-retention/coupled_retention.py','portable_lattice/l12/cross-horizon-joint/cross_horizon.py')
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
    def test_wire_and_extra_explicit_group_refusal(self):
        s=spec();p=panel(s);p['coupled_request']['equality_groups'].append(dict(group_id='redundant',cells=copy.deepcopy(p['coupled_request']['equality_groups'][0]['cells'])))
        q=binding(survey(s),p);r=call(CLI,q);self.assertEqual((r.returncode,r.stdout),(2,b''))
        for raw in [b'{"x":1.0}',b'{"x":-0}',b'{"survey_request":{},"survey_request":{}}',b'\xff',b' '*(2*1024*1024+1)]:
            r=call(CLI,raw=raw);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main()
