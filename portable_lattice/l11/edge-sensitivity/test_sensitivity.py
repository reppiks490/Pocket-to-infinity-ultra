import copy,hashlib,json,pathlib,random,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/'edge_sensitivity.py'
def edge(a,b):return dict(left=a,right=b)
def req(groups,edges,nominated,parts=None):
    return dict(records=[dict(record_id=f'{g}:{j}',group_id=g) for i,g in enumerate(groups) for j in range(i%3+1)],salt='synthetic',partitions=parts or [dict(partition='A',weight=1)],edges=[edge(*e) for e in edges],nominated_edges=[edge(*e) for e in nominated])
def fixture():
    return req(['a','b','c','d','e'],[('a','b'),('a','c'),('b','c'),('c','d')],[('a','b'),('c','d')])
def run(x):
    b=x if type(x) is bytes else json.dumps(x,ensure_ascii=False).encode()
    return subprocess.run([sys.executable,'-I','-B',str(CLI)],input=b,capture_output=True)
def result(x):
    r=run(x)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def pair(e):return tuple(sorted((e['left'],e['right'])))
def bfs(groups,edges,start):
    # Independent level candidate enumeration; lexicographically smallest path
    # among shortest, no project algorithm imports.
    found={start:(start,)};level=[(start,)]
    while level:
        nxt={}
        for path in level:
            for a,b in edges:
                v=b if a==path[-1] else a if b==path[-1] else None
                if v is not None and v not in found:
                    p=path+(v,)
                    if v not in nxt or p<nxt[v]:nxt[v]=p
        found.update(nxt);level=list(nxt.values())
    return found
def groupsets(groups,edges):
    unseen=set(groups);out={}
    while unseen:
        component=tuple(sorted(bfs(groups,edges,min(unseen))))
        unseen.difference_update(component)
        for g in component:out[g]=component
    return out
def cid(m):
    return m[0] if len(m)==1 else 'component-sha256:'+hashlib.sha256(b'pocket-lattice-l11-lock-component-v1\0'+json.dumps(m,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def lane(m,salt,parts):
    digest=hashlib.sha256(b'pocket-lattice-l11-group-v1\0'+json.dumps([salt,cid(m)],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
    bucket=int(digest,16)*sum(p['weight'] for p in parts)//(1<<256)
    for p in sorted(parts,key=lambda x:x['partition']):
        bucket-=p['weight']
        if bucket<0:return p['partition']
class Tests(unittest.TestCase):
    def test_bridge_and_cycle(self):
        y=result(fixture());cases={pair(c['edge']):c for c in y['scenarios']}
        triangle=cases[('a','b')];cut=cases[('c','d')]
        self.assertEqual(triangle['classification'],'nonbridge');self.assertEqual(triangle['alternate_path'],['a','c','b']);self.assertEqual(triangle['changed_component_group_count'],0)
        self.assertEqual(cut['classification'],'bridge');self.assertIsNone(cut['alternate_path'])
        self.assertEqual([x['members'] for x in cut['fragments']],[['a','b','c'],['d']])
        self.assertEqual(cut['changed_component_group_count'],4);self.assertEqual(cut['changed_partition_group_count'],0);self.assertEqual(cut['changed_partition_record_count'],0)
    def test_oracle(self):
        r=random.Random(70449)
        for _ in range(100):
            groups=[str(i) for i in range(r.randint(2,8))]
            edges=[(a,b) for i,a in enumerate(groups) for b in groups[i+1:] if r.random()<.4]
            if not edges:edges=[(groups[0],groups[1])]
            nominations=r.sample(edges,min(len(edges),3))
            x=req(groups,edges,nominations,[dict(partition='A',weight=1),dict(partition='B',weight=2),dict(partition='C',weight=1)])
            y=result(x);before=groupsets(groups,edges)
            for row in y['scenarios']:
                e=pair(row['edge']);remaining=[p for p in edges if p!=e];after=groupsets(groups,remaining)
                paths=bfs(groups,remaining,e[0]);path=paths.get(e[1])
                self.assertEqual(row['classification'],'nonbridge' if path else 'bridge')
                self.assertEqual(row['alternate_path'],list(path) if path else None)
                changed=[g for g in groups if before[g]!=after[g]]
                moved=[g for g in groups if lane(before[g],x['salt'],x['partitions'])!=lane(after[g],x['salt'],x['partitions'])]
                self.assertEqual(row['changed_component_group_count'],len(changed));self.assertEqual(row['changed_partition_group_count'],len(moved))
                self.assertEqual(row['changed_partition_record_count'],sum(q['group_id'] in moved for q in x['records']))
                self.assertEqual({q['group_id'] for q in row['group_changes']},set(changed))
                for q in row['group_changes']:
                    g=q['group_id'];self.assertEqual(q['before_component_id'],cid(before[g]));self.assertEqual(q['after_component_id'],cid(after[g]))
                    self.assertEqual(q['partition_changed'],g in moved)
                    self.assertEqual(q['before_partition'],lane(before[g],x['salt'],x['partitions']));self.assertEqual(q['after_partition'],lane(after[g],x['salt'],x['partitions']))
                self.assertEqual(row['changed_component_record_count'],sum(q['group_id'] in changed for q in x['records']))
    def test_permutation(self):
        x=fixture();y=copy.deepcopy(x);y['records'].reverse();y['edges'].reverse();y['nominated_edges'].reverse()
        for e in y['edges']+y['nominated_edges']:e['left'],e['right']=e['right'],e['left']
        self.assertEqual(run(x).stdout,run(y).stdout)
    def test_refusals(self):
        x=fixture()
        for mutate in [
            lambda q:q['nominated_edges'].append(edge('b','a')),
            lambda q:q['nominated_edges'].append(edge('a','e')),
            lambda q:q['nominated_edges'].append(edge('a','a')),
            lambda q:q['nominated_edges'].append(edge('a','unknown')),
            lambda q:q['edges'].append(edge('b','a')),
            lambda q:q['records'].append(q['records'][0]),
            lambda q:q['partitions'][0].update(weight=True),
            lambda q:q['edges'].append(edge('e','unknown')),
        ]:
            y=copy.deepcopy(x);mutate(y);r=run(y);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for b in [b'{"x":1,"x":1}',b'\xff',b'[]',b' '*4194305]:
            self.assertEqual(run(b).returncode,2)
    def test_empty(self):
        y=result(req([],[],[]));self.assertEqual(y['scenarios'],[]);self.assertEqual(y['baseline_component_count'],0)
        y=result(req(['x'],[],[]));self.assertEqual(y['baseline_component_count'],1)
    def test_bounds(self):
        groups=[f'g{i:03}' for i in range(256)];edges=[(groups[i],groups[i+1]) for i in range(255)];x=req(groups,edges,edges[:16])
        self.assertEqual(run(x).returncode,0)
        y=copy.deepcopy(x);y['nominated_edges'].append(edge(*edges[16]));self.assertEqual(run(y).returncode,2)
        y=copy.deepcopy(x);y['records'].append(dict(record_id='extra',group_id='extra'));self.assertEqual(run(y).returncode,2)
        dense=[f'v{i:02}' for i in range(65)]
        de=[(u,v) for i,u in enumerate(dense) for v in dense[i+1:]]
        x=req(dense,de[:2048],[]);self.assertEqual(run(x).returncode,0)
        x['edges'].append(edge(*de[2048]));self.assertEqual(run(x).returncode,2)
        x=req(['a'],[],[]);x['records']=[dict(record_id=str(i),group_id='a') for i in range(2000)]
        self.assertEqual(run(x).returncode,0)
        x['records'].append(dict(record_id='2000',group_id='a'));self.assertEqual(run(x).returncode,2)
        b=json.dumps(fixture()).encode();self.assertEqual(run(b+b' '*(4194304-len(b))).returncode,0);self.assertEqual(run(b+b' '*(4194305-len(b))).returncode,2)
    def test_independent_not_cumulative(self):
        x=req(['a','b','c'],[('a','b'),('a','c'),('b','c')],[('a','b'),('a','c'),('b','c')])
        for row in result(x)['scenarios']:self.assertEqual(row['classification'],'nonbridge')
    def test_dependency_gate(self):
        import shutil,tempfile
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)/'l11';shutil.copytree(HERE.parent,base)
            cli=base/HERE.name/CLI.name
            for target in (base/'group_split.py',base/'dependency-locked-split'/'dependency_locked.py'):
                b=target.read_bytes();marker=base/'MARKER'
                target.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('unsafe')\n").encode()+b)
                r=subprocess.run([sys.executable,'-I','-B',str(cli)],input=json.dumps(fixture()).encode(),capture_output=True)
                self.assertEqual(r.returncode,2);self.assertFalse(marker.exists());self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr)
                target.write_bytes(b)
if __name__=='__main__':unittest.main()
