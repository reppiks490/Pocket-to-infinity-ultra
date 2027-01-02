import hashlib,json,collections,copy,random,itertools,sys,subprocess,unittest,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('bottleneck.py')
G=ROOT/'portable_lattice/l17/relationship-path-integrity/relationship_path_integrity.py'
DAG=ROOT/'portable_lattice/l17/provenance_dag.py'
FK=ROOT/'portable_lattice/l07/foreign_key_audit.py'
def cj(v,ascii=True):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=ascii,allow_nan=False).encode('ascii' if ascii else 'utf-8')
def sha(v,ascii=True):return hashlib.sha256(cj(v,ascii)).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q,False),capture_output=True,timeout=60)
def get(p,q):
    r=run(p,q)
    assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr)
    return json.loads(r.stdout)
def step(i,ins,outs):return dict(step_id=i,inputs=ins,outputs=outs)
def bind(steps,checks=None,rows=None):
    ids={x for s in steps for x in s['inputs']+s['outputs']}|{'R','T'}
    produced={x for s in steps for x in s['outputs']}
    rows=rows if rows is not None else {i:[{'id':1,'ref':1}] for i in ids}
    graph={'datasets':[dict(dataset_id=i,kind='generated' if i in produced else 'external',sha256=sha(rows[i],False)) for i in sorted(ids)],'steps':steps}
    triples=[(p,s['step_id'],c) for s in steps for p in s['inputs'] for c in s['outputs']]
    checks=triples if checks is None else checks
    links=[]
    for p,s,c in checks:
        f=get(FK,dict(parents=rows[p],children=rows[c],parent_keys=['id'],child_keys=['ref']))
        links.append(dict(parent_dataset_id=p,step_id=s,child_dataset_id=c,parent_keys=['id'],child_keys=['ref'],receipt_sha256=sha(f)))
    used={x for p,s,c in checks for x in (p,c)}
    q=dict(graph=graph,graph_receipt_sha256=sha(get(DAG,graph)),row_digest_domain='utf8_sorted_json_rows_v1',dataset_rows=[dict(dataset_id=i,rows=rows[i]) for i in sorted(used)],relationships=links,source_dataset_id='R',target_dataset_id='T')
    return dict(relationship_request=q,relationship_receipt_sha256=sha(get(G,q)))
def diamond():return [step('p',['R'],['A','B']),step('q',['A','B'],['T'])]
def shared():return [step('p',['R'],['A','B']),step('q',['A','B'],['C']),step('r',['C'],['T'])]
def oracle(req):
    q=req['relationship_request'];rows={d['dataset_id']:d['rows'] for d in q['dataset_rows']}
    status={}
    for l in q['relationships']:
        p,s,c=(l[k] for k in ('parent_dataset_id','step_id','child_dataset_id'))
        pk,ck=l['parent_keys'],l['child_keys']
        def key(r,ks):
            if any(k not in r or r[k] is None for k in ks):return None
            return tuple((type(r[k]).__name__,r[k].hex() if type(r[k]) is float else r[k]) for k in ks)
        counts=collections.Counter(key(r,pk) for r in rows[p])
        fail=None in counts or any(n!=1 for n in counts.values()) or any((k:=key(r,ck)) is None or counts[k]!=1 for r in rows[c])
        status[p,s,c]='fail' if fail else 'unknown' if not rows[c] else 'pass'
    adj=collections.defaultdict(list)
    for s in q['graph']['steps']:
        for p in s['inputs']:
            for c in s['outputs']:adj[p].append((p,s['step_id'],c))
    paths=[]
    def walk(p,inner=(),edges=(),flags=()):
        if p=='T':paths.append((frozenset(inner),frozenset(edges),flags));return
        for e in adj[p]:walk(e[2],inner+(() if e[2]=='T' else (e[2],)),edges+(e,),flags+(status.get(e,'unknown'),))
    walk('R')
    def qualify(allowed):
        a=[(n,e) for n,e,f in paths if set(f)<=allowed]
        best=0
        for k in range(1,len(a)+1):
            if any(all(not(n1&n2 or e1&e2) for (n1,e1),(n2,e2) in itertools.combinations(group,2)) for group in itertools.combinations(a,k)):best=k
            else:break
        return len(a),best
    return qualify({'pass'}),qualify({'pass','unknown'})
class Bottleneck(unittest.TestCase):
    def verify(self,q):
        a,b=oracle(q);r=get(CLI,q)
        self.assertEqual(r['checked_pass'],dict(path_count=str(a[0]),maximum_disjoint_count=str(a[1])))
        self.assertEqual(r['no_checked_failure'],dict(path_count=str(b[0]),maximum_disjoint_count=str(b[1])))
        self.assertEqual(r['relationship_receipt_sha256'],q['relationship_receipt_sha256'])
        self.assertNotIn('paths',r);self.assertNotIn('transition_statuses',r)
        return r
    def test_equal_path_counts_different_bottleneck(self):
        a=self.verify(bind(shared()));b=self.verify(bind(diamond()))
        self.assertEqual(a['checked_pass']['path_count'],b['checked_pass']['path_count'])
        self.assertEqual((a['checked_pass']['maximum_disjoint_count'],b['checked_pass']['maximum_disjoint_count']),('1','2'))
    def test_unknown_only_changes_upper(self):
        a=self.verify(bind(diamond(),[('R','p','A'),('A','q','T')]))
        self.assertEqual(a['checked_pass']['maximum_disjoint_count'],'1');self.assertEqual(a['no_checked_failure']['maximum_disjoint_count'],'2')
    def test_shared_step_not_shared_dataset(self):
        a=self.verify(bind(diamond()));self.assertEqual(a['checked_pass']['maximum_disjoint_count'],'2')
    def test_direct_path_unit(self):
        a=self.verify(bind([step('p',['R'],['T'])]));self.assertEqual(a['checked_pass']['maximum_disjoint_count'],'1')
    def test_unreachable(self):
        a=self.verify(bind([step('p',['R'],['A']),step('q',['Z'],['T'])],[]));self.assertEqual(a['no_checked_failure']['maximum_disjoint_count'],'0')
    def test_failed_and_empty_child(self):
        steps=[step('p',['R'],['T'])]
        a=self.verify(bind(steps,rows={'R':[{'id':1}],'T':[{'ref':2}]}));self.assertEqual(a['no_checked_failure']['path_count'],'0')
        b=self.verify(bind(steps,rows={'R':[{'id':1}],'T':[]}));self.assertEqual(b['checked_pass']['path_count'],'0');self.assertEqual(b['no_checked_failure']['path_count'],'1')
    def test_seeded_small_assignment_oracle(self):
        rng=random.Random(84)
        for _ in range(8):
            st=diamond() if rng.randrange(2) else shared()
            all_edges=[(p,s['step_id'],c) for s in st for p in s['inputs'] for c in s['outputs']]
            self.verify(bind(st,[e for e in all_edges if rng.randrange(2)]))
    def test_residual_reassignment(self):
        st=[step('p',['R'],['A','B']),step('q',['A','B'],['C','D']),step('r',['C','D'],['T'])]
        checks=[(p,z['step_id'],c) for z in st for p in z['inputs'] for c in z['outputs'] if (p,c)!=('B','D')]
        a=self.verify(bind(st,checks))
        self.assertEqual(a['checked_pass'],dict(path_count='3',maximum_disjoint_count='2'))
        self.assertEqual(a['no_checked_failure'],dict(path_count='4',maximum_disjoint_count='2'))
    def test_benign_source_change(self):
        q=bind(diamond())
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for p in (G,DAG,FK,CLI):
                dest=root/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
            path=root/G.relative_to(ROOT);path.write_bytes(path.read_bytes()+b'\n# benign marker\n')
            r=run(root/CLI.relative_to(ROOT),q)
            self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
    def test_refusal(self):
        q=bind(diamond());a=copy.deepcopy(q);a['relationship_receipt_sha256']='0'*64
        b=copy.deepcopy(q);b['relationship_request']['relationships'][0]['receipt_sha256']='0'*64
        for x in (a,b,b'{"relationship_request":{},"relationship_request":{}}',b'{"x":NaN}',b' '*524289):
            r=run(CLI,x);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
if __name__=='__main__':unittest.main()
