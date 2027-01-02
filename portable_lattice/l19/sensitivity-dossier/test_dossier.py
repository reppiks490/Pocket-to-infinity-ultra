"""Independent producer CLI, semantic tables and tiny counterfactual oracles."""
from fractions import Fraction
from html.parser import HTMLParser
import hashlib,itertools,json,random,subprocess,sys,unittest,copy
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
CLI=HERE/'sensitivity_dossier.py'
SURVEY=ROOT/'portable_lattice/l10/joint-feasibility/joint_feasibility.py'
PANEL=ROOT/'portable_lattice/l12/coupled-retention/coupled_retention.py'
S=json.loads((HERE/'survey-example.json').read_text())
P=json.loads((HERE/'panel-example.json').read_text())
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def h(b):return hashlib.sha256(b).hexdigest()
def call(path,q=None,raw=None):return subprocess.run([sys.executable,'-I','-B',str(path)],input=canonical(q) if raw is None else raw,capture_output=True,timeout=60)
def section(mode,request,label):
    dimension={'survey':'survey_joint_threshold_assignments','panel':'panel_retention_completion_support'}[mode]
    rr=call(SURVEY if mode=='survey' else PANEL,request)
    assert rr.returncode==0 and not rr.stderr,rr.stderr
    d=dict(source_id=label,dimension=dimension,request=request)
    return dict(d,source_binding_sha256=h(canonical(d)),request_sha256=h(canonical(request)),receipt_sha256=h(rr.stdout)),json.loads(rr.stdout)
def env(s=None,p=None,labels=('survey label','panel label')):
    a,x=section('survey',copy.deepcopy(S if s is None else s),labels[0])
    b,y=section('panel',copy.deepcopy(P if p is None else p),labels[1])
    return dict(survey=a,panel=b),x,y
def audit(q):
    r=call(CLI,q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr)
    return json.loads(r.stdout)
class Tables(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.rows=[];self.row=None;self.cell=None;self.captions=[];self.caption=None;self.tags=[];self.scopes=[]
    def handle_starttag(self,tag,attrs):
        self.tags.append(tag)
        if tag=='caption':self.caption=''
        elif tag=='tr':self.row=[]
        elif tag in ('th','td'):
            self.cell=''
            if tag=='th':self.scopes.append(dict(attrs).get('scope'))
    def handle_data(self,data):
        if self.cell is not None:self.cell+=data
        if self.caption is not None:self.caption+=data
    def handle_endtag(self,tag):
        if tag=='caption':self.captions.append(self.caption);self.caption=None
        elif tag in ('th','td'):self.row.append(self.cell);self.cell=None
        elif tag=='tr':self.rows.append(self.row);self.row=None
def check_render(r):
    parser=Tables();parser.feed(r['html'])
    tables=[t for s in r['machine']['sections'] for t in s['tables']]
    assert parser.captions==[t['caption'] for t in tables]
    assert parser.rows==[rr for t in tables for rr in [t['headers']]+t['rows']]
    assert all(s in ('row','col') for s in parser.scopes)
    assert not set(parser.tags)&{'script','a','img','iframe','input','form','svg'}
    for t in tables:
        for rr in [t['headers']]+t['rows']:assert '\t'.join(rr)+'\n' in r['text']
    assert r['sha256']=={'machine':h(canonical(r['machine'])),'html':h(r['html'].encode()),'text':h(r['text'].encode())}
def get_s(r):return r['machine']['sections'][0]['summary']
def get_p(r):return r['machine']['sections'][1]['summary']
def direct_panel(req):
    p=req['panel'];ids=p['baseline_roster'];waves=p['selected_waves'];known={(r['id'],r['wave']):'O' if r['observed'] else 'M' if r['eligible'] else 'I' for r in p['records']}
    u=[(i,w) for i in ids for w in waves if (i,w) not in known]
    independent={(w,m):set() for w in waves for m in ('repeat','by_horizon','continuous')}
    coupled={k:set() for k in independent};nc=0
    for v in itertools.product('OMI',repeat=len(u)):
        state=known|dict(zip(u,v));valid=all(len({state[c['id'],c['wave']]!='I' for c in g['cells']})==1 for g in req['equality_groups'])
        nc+=valid
        for j,w in enumerate(waves):
            for m in ('repeat','by_horizon','continuous'):
                obs=elig=0
                for i in ids:
                    s=[state[i,t] for t in waves[:j+1]]
                    if m=='repeat':a,b=s[-1]=='O',s[-1]!='I'
                    elif m=='by_horizon':a,b='O' in s,any(x!='I' for x in s)
                    else:a,b=all(x=='O' for x in s),all(x!='I' for x in s)
                    obs+=a;elig+=b
                independent[w,m].add((obs,elig))
                if valid:coupled[w,m].add((obs,elig))
    return 3**len(u),nc,independent,coupled
def check_panel(req,result):
    ni,nc,I,C=direct_panel(req);assert (ni,nc)==(result['independent_completion_count'],result['coupled_completion_count'])
    for horizon in result['horizons']:
        for name,m in horizon['metrics'].items():
            a,b=I[horizon['wave'],name],C[horizon['wave'],name]
            assert m['excluded_joint_support_pairs']==[list(x) for x in sorted(a-b)]
            for k,pairs in [('independent',a),('coupled',b)]:
                x=m[k]
                assert x['joint_support_pairs']==[list(t) for t in sorted(pairs)]
                assert x['roster_count_bounds']==[min(n for n,d in pairs),max(n for n,d in pairs)]
                assert x['eligible_count_bounds']==[min(d for n,d in pairs),max(d for n,d in pairs)]
                ratios=[Fraction(n,d) for n,d in pairs if d]
                assert x['eligible_ratio_bounds']==([str(min(ratios)),str(max(ratios))] if ratios else None)
                assert x['undefined_eligible_ratio_possible']==any(d==0 for n,d in pairs)
def check_survey(req,result):
    r=req['coupled_request'];waves=r['waves'];shared=set(r['shared_unknown_ids'])
    unknown=[{x['id'] for x in w['records'] if x['eligibility']=='unknown'} for w in waves]
    pairs=[]
    for va in itertools.product((False,True),repeat=len(unknown[0])):
        a=dict(zip(sorted(unknown[0]),va))
        for vb in itertools.product((False,True),repeat=len(unknown[1])):
            b=dict(zip(sorted(unknown[1]),vb))
            if any(a[x]!=b[x] for x in shared):continue
            def rate(w,assignment):
                eligible=[x for x in w['records'] if x['eligibility']=='eligible' or x['eligibility']=='unknown' and assignment[x['id']]]
                if req['metric'].startswith('invited_'):eligible=[x for x in eligible if x['invited']]
                statuses={'complete'} if req['metric'].endswith('_complete') else {'partial','complete'}
                return Fraction(sum(x['invited'] and x['response_status'] in statuses for x in eligible),len(eligible)) if eligible else None
            pairs.append((rate(waves[0],a),rate(waves[1],b)))
    defined=[(a,b) for a,b in pairs if a is not None and b is not None]
    def satisfying(c,a,b):
        x={'before_rate':a,'after_rate':b,'change':b-a}[c['target']];y=Fraction(c['value'])
        return {'<':x<y,'<=':x<=y,'==':x==y,'>=':x>=y,'>':x>y}[c['op']]
    counts=[sum(satisfying(c,a,b) for a,b in defined) for c in req['constraints']]
    joint=sum(all(satisfying(c,a,b) for c in req['constraints']) for a,b in defined)
    assert result['assignment_count']==len(pairs) and result['both_defined_assignment_count']==len(defined)
    assert result['undefined_assignment_count']==len(pairs)-len(defined) and result['satisfying_assignment_count']==joint
    assert [c['satisfying_assignment_count'] for c in result['constraint_results']]==counts
class Test(unittest.TestCase):
    def test_false_marginal_conjunction_and_narrowed_panel(self):
        q,_,_=env();r=audit(q);check_render(r);s,p=get_s(r),get_p(r)
        check_survey(S,s);check_panel(P,p)
        self.assertEqual(s['classification'],'infeasible');self.assertTrue(s['each_constraint_individually_attainable_jointly_impossible'])
        last=p['horizons'][-1]['metrics']['continuous']
        self.assertEqual(last['independent']['eligible_ratio_bounds'],['0','1/2'])
        self.assertEqual(last['coupled']['eligible_ratio_bounds'],['0','1/3'])
    def test_labels_escape_and_no_witness_ids(self):
        q,_,_=env(labels=('<script>synthetic</script>','A&B <img>'));r=audit(q);check_render(r)
        self.assertNotIn('<script>',r['html']);self.assertIn('&lt;script&gt;',r['html'])
        self.assertNotIn('unknown_assignments',json.dumps(r));self.assertNotIn('known_states',json.dumps(r));self.assertNotIn('completion":',json.dumps(r))
    def test_zero_denominator_not_zero_rate(self):
        s=copy.deepcopy(S)
        for w in s['coupled_request']['waves']:w['records']=[]
        s['coupled_request']['shared_unknown_ids']=[]
        p={'panel':{'baseline_roster':[],'later_waves':['w'],'selected_waves':['w'],'records':[]},'equality_groups':[]}
        q,_,_=env(s,p);r=audit(q);check_render(r);check_survey(s,get_s(r));check_panel(p,get_p(r))
        self.assertEqual(get_s(r)['classification'],'undefined_only')
        self.assertIn('Unavailable',r['text'])
    def test_feasible_uncoupled(self):
        s=copy.deepcopy(S);s['coupled_request']['shared_unknown_ids']=[]
        p=copy.deepcopy(P);p['equality_groups']=[]
        q,_,_=env(s,p);r=audit(q);check_survey(s,get_s(r));check_panel(p,get_p(r))
        self.assertEqual(get_s(r)['classification'],'feasible')
    def test_digest_refusal(self):
        q,_,_=env()
        for side in ('survey','panel'):
            for k in ('source_binding_sha256','request_sha256','receipt_sha256'):
                b=copy.deepcopy(q);b[side][k]='0'*64
                p=call(CLI,b);self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_transport_and_role_refusal(self):
        q,_,_=env()
        for bad in [b'{"survey":{},"survey":{}}',b'\xff',b' '* (2*1024*1024+1),b'{"x":1.0}']:
            p=call(CLI,raw=bad);self.assertEqual((p.returncode,p.stdout),(2,b''))
        for key,val in [('source_id','evil\nlabel'),('dimension','other'),('request',None)]:
            b=copy.deepcopy(q);b['survey'][key]=val
            p=call(CLI,b);self.assertEqual((p.returncode,p.stdout),(2,b''))
    def test_seeded_counterfactual_oracles(self):
        rng=random.Random(199)
        for _ in range(12):
            s=copy.deepcopy(S);s['coupled_request']['shared_unknown_ids']=rng.choice([[],['x']])
            s['constraints']=[dict(target=rng.choice(['before_rate','after_rate','change']),op=rng.choice(['==','>=','<']),value=rng.choice(['0','1/2','-1/3'])) for i in range(2)]
            p=copy.deepcopy(P);p['equality_groups']=rng.choice([[],P['equality_groups']])
            for v in p['panel']['records']:v['observed']=bool(rng.randrange(2))
            q,_,_=env(s,p);r=audit(q);check_survey(s,get_s(r));check_panel(p,get_p(r));check_render(r)
    def test_pin_mismatch_and_missing_before_activation(self):
        import tempfile,shutil
        q,_,_=env()
        paths=('portable_lattice/l10/joint-feasibility/joint_feasibility.py',
               'portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py',
               'portable_lattice/l10/bounds/eligibility_bounds.py',
               'portable_lattice/l10/survey_flow.py',
               'portable_lattice/l12/coupled-retention/coupled_retention.py',
               'portable_lattice/l12/roster-retention-bounds/retention_bounds.py',
               'portable_lattice/l12/attrition.py')
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);entry=root/CLI.relative_to(ROOT);entry.parent.mkdir(parents=True)
            shutil.copyfile(CLI,entry)
            for f in paths:
                target=root/f;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/f,target)
            for f in paths:
                target=root/f;original=target.read_bytes();marker=root/'marker'
                # Disposable benign payload must never activate.
                payload=("from pathlib import Path\nPath("+repr(str(marker))+").write_text('bad')\n").encode()
                target.write_bytes(payload+b' '*(len(original)-len(payload)))
                r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
                self.assertFalse(marker.exists())
                target.unlink()
                r=call(entry,q);self.assertEqual((r.returncode,r.stdout,r.stderr),(2,b'',b'{"error":"DEPENDENCY_MISMATCH"}\n'))
                target.write_bytes(original)
            restored=call(entry,q)
            self.assertEqual(restored.returncode,0);self.assertEqual(restored.stdout,call(CLI,q).stdout)
    def test_survey_partly_undefined_and_panel_zero_feasible(self):
        s=copy.deepcopy(S)
        for wave in s['coupled_request']['waves']:wave['records']=[x for x in wave['records'] if x['id']=='x']
        p={'panel':{'baseline_roster':['k'],'later_waves':['w'],'selected_waves':['w'],'records':[]},'equality_groups':[]}
        q,_,_=env(s,p);r=audit(q);check_survey(s,get_s(r));check_panel(p,get_p(r));check_render(r)
        self.assertEqual(get_s(r)['undefined_assignment_count'],1)
        m=get_p(r)['horizons'][0]['metrics']['repeat']['coupled']
        self.assertTrue(m['undefined_eligible_ratio_possible']);self.assertEqual(m['eligible_ratio_bounds'],['0','1'])
    def test_changed_request_with_rebound_hash_old_receipt(self):
        q,_,_=env()
        for role in ('survey','panel'):
            b=copy.deepcopy(q)
            if role=='survey':b[role]['request']['coupled_request']['shared_unknown_ids']=[]
            else:b[role]['request']['equality_groups']=[]
            x=b[role];x['request_sha256']=h(canonical(x['request']));x['source_binding_sha256']=h(canonical({k:x[k] for k in ('source_id','dimension','request')}))
            r=call(CLI,b);self.assertEqual((r.returncode,r.stdout),(2,b''))
if __name__=='__main__':unittest.main()
