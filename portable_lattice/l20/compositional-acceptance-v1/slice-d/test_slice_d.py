"""Synthetic independent controls for fixed separate-domain composition."""
import copy,datetime as dt,hashlib,html.parser,itertools,json,os,pathlib,random,shutil,subprocess,sys,tempfile,unittest
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CLI=HERE/'slice_d.py'
ENV={'PATH':os.defpath,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1'}
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def ts(i):return (dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)+dt.timedelta(seconds=i)).isoformat().replace('+00:00','Z')
def invoke(args,data,root=ROOT):
    env=dict(ENV,PYTHONPATH=str(root))
    return subprocess.run([sys.executable,*args],cwd=root,input=canon(data) if type(data) is not bytes else data,capture_output=True,env=env,timeout=30)
def obj(args,data):
    p=invoke(args,data);assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
    return json.loads(p.stdout)
def make(uncertain,capacity,alignment):
    u=obj(['-I','-B','portable_lattice/l03/uncertain-grid/uncertain_grid.py'],uncertain)
    c=obj(['-B','-m','portable_lattice.l09.capacity-envelope.envelope'],capacity)
    return {'uncertain_grid':{'source_id':'Points <x> &','request':uncertain,'receipt_sha256':digest(u)},
            'capacity':{'source_id':'Demand & capacity','request':capacity,'receipt_sha256':digest(c)},'alignment':alignment}
def grid(ranges=((0,1),(0,1),(1,4),(6,7)),end=5,step=1):
    return dict(start=ts(0),end=ts(end),step_seconds=step,observations=[dict(id=str(i),earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in enumerate(ranges)])
def cap(window=(0,5),intervals=None,schedule=None):
    return dict(window=list(window),intervals=[dict(id='a',start=0,end=4,weight=2),dict(id='b',start=2,end=5,weight=0)] if intervals is None else intervals,schedule=[dict(start=0,end=2,min_capacity=0,max_capacity=0),dict(start=3,end=5,min_capacity=1,max_capacity=3)] if schedule is None else schedule)
def separate():return {'mode':'separate'}
def aligned():return {'mode':'declared_second_offsets','origin':ts(0)}
def run(req,root=ROOT):return invoke(['-I','-B',str(root/'portable_lattice/l20/compositional-acceptance-v1/slice-d/slice_d.py')],req,root)
def all_matchings(edges):
    out=[]
    def go(k,used):
        if k==len(edges):out.append(set(used));return
        go(k+1,used)
        for j in edges[k]:
            if j not in used:go(k+1,used|{j})
    go(0,set());n=max(map(len,out));return n,[x for x in out if len(x)==n]
class Tables(html.parser.HTMLParser):
    def __init__(self):super().__init__();self.tags=[];self.attrs=[]
    def handle_starttag(self,tag,attrs):self.tags.append(tag);self.attrs.append((tag,dict(attrs)))
class Tests(unittest.TestCase):
    def good(self,q):
        p=run(q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr)
        v=json.loads(p.stdout)
        self.assertFalse(v['combined_score_available']);self.assertFalse(v['physical_timestamp_inferred'])
        self.assertEqual(v['uncertain_grid_receipt_sha256'],q['uncertain_grid']['receipt_sha256'])
        self.assertEqual(v['capacity_receipt_sha256'],q['capacity']['receipt_sha256'])
        self.assertEqual(digest(v['dossier']),v['dossier_sha256'])
        self.assertEqual(digest(v['dossier']['machine']),v['dossier']['machine_sha256'])
        self.assertEqual(hashlib.sha256(v['dossier']['html'].encode()).hexdigest(),v['dossier']['html_sha256'])
        self.assertEqual(hashlib.sha256(v['dossier']['text'].encode()).hexdigest(),v['dossier']['text_sha256'])
        self.assertFalse(v['dossier']['machine']['combined_score_available'])
        self.assertEqual(v['executed_families'],['L03','L09','L19'])
        self.assertEqual(v['dossier_request']['frontier']['request'],None)
        return v
    def refuse(self,q,root=ROOT):
        p=run(q,root);self.assertEqual((p.returncode,p.stdout),(2,b''),p.stderr);self.assertIn('error',json.loads(p.stderr))
    def test_separate_multi_range_and_unknown_capacity(self):
        q=make(grid(),cap(),separate());v=self.good(q)
        self.assertIsNone(v['dossier_request']['grid']['request'])
        self.assertIsNone(v['exact_point_grid_receipt'])
        self.assertEqual(v['uncertain_grid_receipt']['maximum_distinct_coverage'],2)
        self.assertEqual(v['capacity_receipt']['durations']['unknown'],1)
        self.assertEqual(v['capacity_receipt']['durations']['guaranteed_overload'],2)
        self.assertEqual(v['alignment_status'],'separate_domains')
    def test_explicit_aligned_degeneracy_duplicates_outside(self):
        q=make(grid(((0,1),(0,1),(2,3),(6,7))),cap(),aligned());v=self.good(q)
        g=v['exact_point_grid_receipt'];self.assertEqual(g['observed_buckets'],2)
        self.assertEqual(g['duplicate_on_grid_observations'],1);self.assertEqual(g['out_of_window_observations'],1)
        self.assertEqual(g['observed_buckets'],v['uncertain_grid_receipt']['maximum_distinct_coverage'])
        self.assertEqual(v['alignment_status'],'explicit_degenerate_point_tags')
        self.assertEqual(v['dossier_request']['grid']['request']['observations'],[ts(0),ts(0),ts(2),ts(6)])
        self.assertEqual(v['dossier_request']['interval']['request']['intervals'],[{k:r[k] for k in ('id','start','end')} for r in q['capacity']['request']['intervals']])
    def test_misaligned_declarations_refuse(self):
        for u,c,a in [(grid(),cap(),aligned()),(grid(((0,1),),step=2),cap(),aligned()),(grid(((0,1),)),cap((0,6),[],[]),aligned()),(grid(((0,1),)),cap(),{'mode':'declared_second_offsets','origin':ts(1)})]:
            with self.subTest(a=a,u=u):self.refuse(make(u,c,a))
    def test_separate_incompatible_coordinates_not_converted(self):
        q=make(grid(((0,1),),end=5,step=2),cap((-2,8),[],[]),separate());v=self.good(q)
        self.assertEqual(v['dossier_request']['interval']['request']['window'],[-2,8]);self.assertIsNone(v['exact_point_grid_receipt'])
    def test_synthetic_empty_domain(self):
        v=self.good(make(grid((),end=0),cap((0,0),[],[]),aligned()))
        self.assertIsNone(v['uncertain_grid_receipt']['maximum_coverage_fraction']);self.assertIsNone(v['exact_point_grid_receipt']['observed_fraction'])
        self.assertIsNone(v['capacity_receipt']['unit_time']['capacity'])
    def test_receipt_mismatch_refuses(self):
        q=make(grid(),cap(),separate())
        for side in ('uncertain_grid','capacity'):
            bad=copy.deepcopy(q);bad[side]['receipt_sha256']='0'*64;self.refuse(bad)
        bad=copy.deepcopy(q);bad['uncertain_grid']['request']['observations'][0]['earliest']=ts(-1);self.refuse(bad)
    def test_exact_dossier_independent_actual_cli(self):
        for q in (make(grid(),cap(),separate()),make(grid(((0,1),(1,2))),cap(),aligned())):
            v=self.good(q)
            direct=obj(['-B','-m','portable_lattice.l19.exception-dossier.dossier'],v['dossier_request'])
            self.assertEqual(canon(v['dossier']),canon(direct))
            p=v['dossier_request']['interval']['request'];direct_interval=obj(['-I','-B','portable_lattice/l09/interval_ledger.py'],p)
            self.assertEqual(digest(direct_interval),v['capacity_receipt']['root_interval_ledger_sha256'])
    def test_supplement_safe_separate_table(self):
        v=self.good(make(grid(),cap(),separate()));s=v['supplement'];parser=Tables();parser.feed(s['html'])
        self.assertIn('table',parser.tags);self.assertNotIn('script',parser.tags)
        self.assertNotIn('<x>',s['html']);self.assertIn('&lt;x&gt;',s['html'])
        self.assertEqual(hashlib.sha256(s['html'].encode()).hexdigest(),s['html_sha256'])
        self.assertEqual(hashlib.sha256(s['text'].encode()).hexdigest(),s['text_sha256'])
        self.assertIn('not observed',s['text']);self.assertTrue(any(tag=='th' and a.get('scope')=='col' for tag,a in parser.attrs))
    def test_seeded_small_independent_optima(self):
        rng=random.Random(2031)
        for _ in range(10):
            ranges=[(a:=rng.randrange(-1,5),rng.randrange(a+1,7)) for _ in range(rng.randrange(6))]
            v=self.good(make(grid(ranges,end=4),cap((0,4),[],[]),separate()))
            e=[[i for i in range(4) if a<=i<b] for a,b in ranges];n,opts=all_matchings(e);u=v['uncertain_grid_receipt']
            self.assertEqual(u['maximum_distinct_coverage'],n)
            for i,b in enumerate(u['buckets']):self.assertEqual(b['status'],'forced' if all(i in o for o in opts) else 'optional' if any(i in o for o in opts) else 'uncoverable')
    def test_seeded_independent_duration_unit_oracle(self):
        rng=random.Random(2032)
        for j in range(8):
            start,end=-2,5
            intervals=[dict(id=str(i),start=(a:=rng.randrange(-4,7)),end=rng.randrange(a,8),weight=rng.randrange(4)) for i in range(rng.randrange(6))]
            schedule=[dict(start=t,end=t+1,min_capacity=(lo:=rng.randrange(3)),max_capacity=rng.randrange(lo,4)) for t in range(start,end) if rng.randrange(2)]
            v=self.good(make(grid(((0,3),),end=4),cap((start,end),intervals,schedule),separate()))
            r=v['capacity_receipt'];known=unknown=guaranteed=possible=known_demand=unknown_demand=0
            deflo=defhi=caplo=caphi=0
            for t in range(start,end):
                load=sum(x['weight'] for x in intervals if x['start']<=t<x['end'])
                spans=[x for x in schedule if x['start']<=t<x['end']]
                if not spans:unknown+=1;unknown_demand+=load;continue
                known+=1;known_demand+=load;lo,hi=spans[0]['min_capacity'],spans[0]['max_capacity']
                guaranteed+=int(load>hi);possible+=int(load>lo);deflo+=max(0,load-hi);defhi+=max(0,load-lo);caplo+=lo;caphi+=hi
            self.assertEqual((r['durations']['known'],r['durations']['unknown'],r['durations']['guaranteed_overload'],r['durations']['possible_overload']),(known,unknown,guaranteed,possible))
            self.assertEqual((r['unit_time']['known_demand'],r['unit_time']['unknown_demand']),(str(known_demand),str(unknown_demand)))
            self.assertEqual(r['unit_time']['deficit'],{'min':str(deflo),'max':str(defhi)} if known else None)
            self.assertEqual(r['unit_time']['capacity'],{'min':str(caplo),'max':str(caphi)} if known else None)
    def test_bounds_and_malformed(self):
        q=make(grid(),cap(),separate())
        for bad in [b'{}',b'\xff',b'{"uncertain_grid":{},"uncertain_grid":{},"capacity":{},"alignment":{}}',b'{"x":1.0}',b'{"x":-0}',dict(q,extra=True),dict(q,alignment={'mode':'guess'}),dict(q,alignment={'mode':'separate','origin':ts(0)})]:self.refuse(bad)
        weird=copy.deepcopy(q);weird['capacity']['source_id']=weird['uncertain_grid']['source_id'];self.refuse(weird)
        raw=canon(q);self.assertEqual(run(raw+b' '*(524288-len(raw))).returncode,0)
        self.refuse(raw+b' '*(524289-len(raw)))
    def test_dependencies_refuse_before_activation(self):
        q=make(grid(),cap(),separate())
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);shutil.copytree(ROOT/'portable_lattice',p/'portable_lattice')
            dep=p/'portable_lattice/l03/grid_coverage.py';marker=p/'marker'
            dep.write_bytes(dep.read_bytes()+('\nimport pathlib\npathlib.Path('+repr(str(marker))+').touch()\n').encode())
            self.refuse(q,p);self.assertFalse(marker.exists())
    def test_upper_grid_capacity_bound(self):
        q=make(grid(tuple((i,i+1) for i in range(64)),end=64),cap((0,64),[dict(id=str(i),start=i,end=i+1,weight=1) for i in range(64)],[dict(start=i,end=i+1,min_capacity=0,max_capacity=1) for i in range(64)]),aligned())
        v=self.good(q);self.assertEqual(v['uncertain_grid_receipt']['maximum_distinct_coverage'],64);self.assertEqual(v['capacity_receipt']['durations']['possible_only_overload'],64)
        bad=copy.deepcopy(q);bad['capacity']['request']['intervals'].append(dict(id='extra',start=0,end=1,weight=0));self.refuse(bad)
if __name__=='__main__':unittest.main()
