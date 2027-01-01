import collections,copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('relationship_path_integrity.py')
G=ROOT/'portable_lattice/l17/provenance_dag.py'
FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
MASKS=('all_checked_pass','failure_only','unreviewed_only','failure_and_unreviewed')
def cj(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False)
def sha(v,ascii=True):return hashlib.sha256(cj(v,ascii).encode('utf-8')).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q,False).encode('utf-8'),capture_output=True,timeout=60)
def get(p,q):
    x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return json.loads(x.stdout)
def step(i,ins,outs):return dict(step_id=i,inputs=ins,outputs=outs)
def link(p,s,c,pk=('id',),ck=('ref',)):return dict(parent_dataset_id=p,step_id=s,child_dataset_id=c,parent_keys=list(pk),child_keys=list(ck))
def bind(graph_steps,rows,links,source='R',target='T',unbound=()):
    ids={x for s in graph_steps for x in s['inputs']+s['outputs']}|set(rows)|set(unbound)|{source,target}
    produced={x for s in graph_steps for x in s['outputs']}
    graph=dict(datasets=[dict(dataset_id=i,kind='generated' if i in produced else 'external',sha256=sha(rows[i],False) if i in rows else hashlib.sha256(i.encode()).hexdigest()) for i in sorted(ids)],steps=graph_steps)
    br=[]
    for l in links:
        fq=dict(parents=rows[l['parent_dataset_id']],children=rows[l['child_dataset_id']],parent_keys=l['parent_keys'],child_keys=l['child_keys'])
        br.append(dict(l,receipt_sha256=sha(get(FK,fq))))
    known={x for l in links for x in (l['parent_dataset_id'],l['child_dataset_id'])}
    return dict(graph=graph,graph_receipt_sha256=sha(get(G,graph)),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=i,rows=rows[i]) for i in sorted(known)],relationships=br,source_dataset_id=source,target_dataset_id=target)
def sample(orphan=True,checked=True):
    steps=[step('p',['R'],['B']),step('q',['R'],['C']),step('r',['B','C'],['T'])]
    rows={'R':[{'id':1}],'B':[{'id':1,'ref':1}],'C':[{'id':1,'ref':2 if orphan else 1}],'T':[{'ref':1}]}
    links=[link('R','p','B'),link('R','q','C'),link('B','r','T')]
    if checked:links.append(link('C','r','T'))
    return bind(steps,rows,links)
def typed(v):return type(v).__name__,v.hex() if type(v) is float else v
def classify(parent,child,pk,ck):
    def getkey(r,keys):
        if any(k not in r for k in keys):return None,'absent'
        if any(r[k] is None for k in keys):return None,'null'
        return tuple(typed(r[k]) for k in keys),None
    p=[getkey(r,pk) for r in parent];pc=collections.Counter(k for k,s in p if s is None)
    c1=collections.Counter(s or ('unique' if pc[k]==1 else 'duplicate') for k,s in p)
    c2=collections.Counter(s or ('orphan' if pc[k]==0 else 'valid' if pc[k]==1 else 'ambiguous') for k,s in [getkey(r,ck) for r in child])
    return dict(parents=dict(input=len(parent),**{x:c1[x] for x in ('unique','duplicate','absent','null')}),children=dict(input=len(child),**{x:c2[x] for x in ('valid','ambiguous','orphan','absent','null')}))
def oracle(q):
    rows={x['dataset_id']:x['rows'] for x in q['dataset_rows']};verdict={};counts={}
    for z in q['relationships']:
        k=z['parent_dataset_id'],z['step_id'],z['child_dataset_id']
        c=classify(rows[k[0]],rows[k[2]],z['parent_keys'],z['child_keys']);counts[k]=c
        verdict[k]=1 if c['parents']['unique']!=c['parents']['input'] or c['children']['valid']!=c['children']['input'] else 2 if not c['children']['input'] else 0
    adj=collections.defaultdict(list);full={}
    for s in q['graph']['steps']:
        for p in s['inputs']:
            for c in s['outputs']:
                k=p,s['step_id'],c;m=verdict.get(k,2);adj[p].append((c,m));full[k]=m
    n=collections.Counter()
    def walk(p,mask):
        if p==q['target_dataset_id']:n[mask]+=1;return
        for c,m in adj[p]:walk(c,mask|m)
    walk(q['source_dataset_id'],0)
    return {k:str(n[i]) for i,k in enumerate(MASKS)},full,counts
class Integrity(unittest.TestCase):
    def check(self,q):
        x=get(CLI,q);n,full,c=oracle(q);self.assertEqual(x['path_counts'],n);self.assertEqual(x['all_declared_path_count'],str(sum(map(int,n.values()))))
        self.assertEqual(x['actual_fk_receipt_count'],len(q['relationships']));self.assertEqual(x['graph_receipt_sha256'],q['graph_receipt_sha256'])
        status={0:'checked_pass',1:'checked_fail',2:'unreviewed'}
        got={(t['parent_dataset_id'],t['step_id'],t['child_dataset_id']):t for t in x['transition_statuses']}
        self.assertEqual(set(got),set(full))
        for k,m in full.items():
            self.assertEqual(got[k]['path_status'],status[m]);self.assertEqual(got[k]['counts'],c.get(k))
        self.assertNotIn('rows',x);self.assertNotIn('parent_keys',x);return x
    def bad(self,q):
        x=run(CLI,q);self.assertEqual(x.returncode,2,x.stderr);self.assertFalse(x.stdout)
    def test_same_topology_different_evidence(self):
        a=self.check(sample(True,False));b=self.check(sample(False,True));self.assertEqual(a['all_declared_path_count'],b['all_declared_path_count'])
        self.assertEqual(a['path_counts'],dict(all_checked_pass='1',failure_only='0',unreviewed_only='0',failure_and_unreviewed='1'))
        self.assertEqual(b['path_counts']['all_checked_pass'],'2')
    def test_all_unreviewed_and_empty_child(self):
        steps=[step('p',['R'],['T'])]
        a=self.check(bind(steps,{},[]));self.assertEqual(a['path_counts']['unreviewed_only'],'1');self.assertEqual(a['actual_fk_receipt_count'],0)
        b=self.check(bind(steps,{'R':[{'id':1}],'T':[]},[link('R','p','T')]))
        self.assertEqual(b['path_counts']['unreviewed_only'],'1');self.assertEqual(b['transition_statuses'][0]['detail_status'],'empty_children_unqualified')
    def test_bad_parent_empty_child(self):
        x=self.check(bind([step('p',['R'],['T'])],{'R':[{'id':1}]*2,'T':[]},[link('R','p','T')]))
        self.assertEqual(x['path_counts']['failure_only'],'1')
    def test_typed_null_absent_duplicate(self):
        rows={'R':[{'id':True},{'id':1},{'id':1},{'id':1.0},{'id':-0.0},{'id':None},{}],
              'T':[{'ref':True},{'ref':1},{'ref':1.0},{'ref':0.0},{'ref':-0.0},{'ref':None},{}]}
        x=self.check(bind([step('p',['R'],['T'])],rows,[link('R','p','T')]))
        self.assertEqual(x['transition_statuses'][0]['counts']['children'],dict(input=7,valid=3,ambiguous=1,orphan=1,absent=1,null=1))
    def test_content_binding_and_stale_receipts(self):
        q=sample();x=copy.deepcopy(q);x['dataset_rows'][0]['rows'][0]['hidden']='changed';self.bad(x)
        x=copy.deepcopy(q);x['relationships'][0]['receipt_sha256']='0'*64;self.bad(x)
        x=copy.deepcopy(q);x['graph_receipt_sha256']='0'*64;self.bad(x)
        # Same row multiset, changed physical row order must not bind.
        q=bind([step('p',['R'],['T'])],{'R':[{'id':1},{'id':2}],'T':[{'ref':1}]},[link('R','p','T')]);x=copy.deepcopy(q);next(z for z in x['dataset_rows'] if z['dataset_id']=='R')['rows'].reverse();self.bad(x)
    def test_invalid_or_unrelated_link(self):
        q=sample();x=copy.deepcopy(q);x['relationships'][0]['step_id']='q';self.bad(x)
        x=copy.deepcopy(q);x['relationships']+=x['relationships'][:1];self.bad(x)
        x=copy.deepcopy(q);x['graph']['steps'][0]['inputs'].append('T');x['graph_receipt_sha256']=sha(get(G,x['graph']));self.bad(x)
        x=copy.deepcopy(q);x['dataset_rows'].append(dict(dataset_id='unused',rows=[]));self.bad(x)
    def test_unreachable(self):
        g=[step('p',['R'],['A']),step('q',['X'],['T'])]
        x=self.check(bind(g,{},[]));self.assertEqual(x['all_declared_path_count'],'0');self.assertEqual(x['classification'],'unreachable')
    def test_big_count_and_caps(self):
        steps=[step('p',['R'],['a0','b0'])];prior=['a0','b0']
        for i in range(1,12):
            now=[f'a{i}',f'b{i}'];steps.append(step(f'p{i}',prior,now));prior=now
        steps.append(step('last',prior,['T']));q=bind(steps,{},[]);x=get(CLI,q);self.assertEqual(x['all_declared_path_count'],str(2**12))
        self.bad(bind([step('p',['R'],['T'])],{'R':[{'id':i} for i in range(128)],'T':[{'ref':1}]},[link('R','p','T')]))
    def test_seeded_graph_oracle(self):
        rng=random.Random(20270101)
        for _ in range(20):
            ids=['R','A','B','C','T'];steps=[];rows={i:[{'id':1,'ref':rng.randrange(1,3)}] for i in ids}
            links=[]
            for j,c in enumerate(ids[1:],1):
                ins=[p for p in ids[:j] if rng.randrange(2)] or [ids[j-1]]
                s='p'+str(j);steps.append(step(s,ins,[c]))
                links.extend(link(p,s,c) for p in ins if rng.randrange(2))
            self.check(bind(steps,rows,links[:8]))
    def test_wire(self):
        q=cj(sample()).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for z in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(z)
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l17g-test-') as d:
            t=Path(d)
            for p in (CLI,G,FK):
                out=t/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
            marker=t/'marker';p=t/FK.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),sample());self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
