"""Actual fixed Node CLI vs reviewed Python and independent graph oracle."""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
MAX=2*1024*1024
PINS={
 'portable_lattice/l17/impact/lineage_impact.py':('f644742f2a0300cd4009fb9fd6148326689aaff7714f09ef7b24911cab0c6740','7d52d68d3156df031a4f22573b11f1c6337ec44f',6946),
 'portable_lattice/l17/provenance_dag.py':('ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6','6b6100c5eb0b08bcdd89bfd02e95250de1eddbe2',8332)}
sha=lambda b:hashlib.sha256(b).hexdigest()
def check(ok):
    if not ok:raise ValueError('Independent graph witness mismatch')
def canon(v,ascii=True):return json.dumps(v,sort_keys=True,ensure_ascii=ascii,allow_nan=False,separators=(',',':')).encode('utf-8')
def check_pins():
    for n,(h,g,size) in PINS.items():
        p=ROOT/n;check(p.is_file() and not p.is_symlink() and p.resolve()==p and p.stat().st_size==size)
        b=p.read_bytes();check(sha(b)==h and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==g)
def oracle(spec,result):
    # Independent graph projection: topological relaxation for distances plus
    # union-find for weak components; no predecessor BFS tie selection reused.
    datasets={d['dataset_id']:d for d in spec['datasets']}
    steps={s['step_id']:s for s in spec['steps']}
    nodes=[('dataset',d) for d in datasets]+[('step',s) for s in steps]
    degree={v:0 for v in nodes};adj={v:set() for v in nodes};parent={v:v for v in nodes}
    def find(v):
        while parent[v]!=v:
            parent[v]=parent[parent[v]];v=parent[v]
        return v
    def add(a,b):
        check(b not in adj[a]);adj[a].add(b);degree[b]+=1;parent[find(a)]=find(b)
    for name,s in steps.items():
        for d in s['inputs']:add(('dataset',d),('step',name))
        for d in s['outputs']:add(('step',name),('dataset',d))
    q=[v for v in nodes if not degree[v]];order=[]
    while q:
        v=q.pop();order.append(v)
        for u in adj[v]:
            degree[u]-=1
            if degree[u]==0:q.append(u)
    check(len(order)==len(nodes))
    claims={'datasets':[datasets[k] for k in sorted(datasets)],'steps':[{'step_id':k,'inputs':sorted(steps[k]['inputs']),'outputs':sorted(steps[k]['outputs'])} for k in sorted(steps)]}
    check(result['graph_claims_sha256']==sha(b'pocket-lattice-l17-claims-v1\x00'+canon(claims,False)))
    edges=sum(len(x) for x in adj.values());external=sum(d['kind']=='external' for d in datasets.values())
    check(result['graph_counts']=={'datasets':len(datasets),'steps':len(steps),'external_datasets':external,'generated_datasets':len(datasets)-external,
      'declared_edges':edges,'known_edges':edges,'missing_edges':0,'multiple_producer_datasets':0,'external_producer_datasets':0,
      'undeclared_producer_datasets':0,'cyclic_components':0,'cycle_witness_edges':0})
    seeds=sorted(c['dataset_id'] for c in spec['changes']);change={c['dataset_id']:c for c in spec['changes']}
    check(result['seed_dataset_ids']==seeds and [x['seed_dataset_id'] for x in result['per_change']]==seeds)
    ancestors=defaultdict(set);witness_count=0;path_count=0
    for entry in result['per_change']:
        seed=entry['seed_dataset_id'];c=change[seed];check(entry['before_sha256']==c['before_sha256'] and entry['after_sha256']==c['after_sha256'])
        start=('dataset',seed);dist={start:0}
        for u in order:
            if u not in dist:continue
            for v in adj[u]:dist[v]=min(dist.get(v,len(nodes)+1),dist[u]+1)
        reached=sorted(v[1] for v in dist if v[0]=='dataset' and v!=start)
        check([x['dataset_id'] for x in entry['downstream']]==reached)
        for w in entry['downstream']:
            target=('dataset',w['dataset_id']);path=[(n['type'],n['id']) for n in w['witness_nodes']]
            check(path[0]==start and path[-1]==target and len(path)-1==dist[target]==w['distance_edges'])
            check(len(path)%2==1 and all(v in adj[u] and u[0]!=v[0] for u,v in zip(path,path[1:])))
            check(w['edge_roles']==['input' if u[0]=='dataset' else 'output' for u in path[:-1]])
            ancestors[target[1]].add(seed);witness_count+=len(path);path_count+=1
    affected=sorted(ancestors);nonseeds=sorted(set(affected)-set(seeds));not_reached=sorted(set(datasets)-set(affected)-set(seeds))
    components={find(('dataset',s)) for s in seeds}
    disconnected=sorted(d for d in datasets if find(('dataset',d)) not in components)
    check(result['affected_dataset_ids']==affected and result['affected_nonseed_dataset_ids']==nonseeds)
    check(result['not_reached_nonseed_dataset_ids']==not_reached and result['disconnected_dataset_ids']==disconnected)
    check(result['weakly_related_not_reached_dataset_ids']==sorted(set(not_reached)-set(disconnected)))
    check(result['combined_affected']==[{'dataset_id':d,'changed_ancestor_dataset_ids':sorted(ancestors[d]),'multiple_changed_ancestors':len(ancestors[d])>1} for d in affected])
    check(result['witness_nodes_total']==witness_count and result['graph_integrity_valid'] is True)
    for key in ('actual_invalidation_verified','execution_performed','actual_file_or_dataset_changed','source_completeness_verified'):check(result[key] is False)
    return path_count,witness_count

def d(n,kind='external'):return {'dataset_id':n,'kind':kind,'sha256':sha(n.encode())}
def s(n,ins,outs):return {'step_id':n,'inputs':ins,'outputs':outs}
def c(n):return {'dataset_id':n,'before_sha256':sha(n.encode()),'after_sha256':sha(('new\x00'+n).encode())}
def req(ds,ss,seeds):return {'datasets':ds,'steps':ss,'changes':[c(n) for n in seeds]}
def chain(n,long=False):
    prefix='😀'*250 if long else ''
    names=[prefix+f'd{i:03}' for i in range(n+1)]
    return req([d(names[0])]+[d(k,'generated') for k in names[1:]],[s(prefix+f's{i:03}',[names[i]],[names[i+1]]) for i in range(n)],[names[0]])
def positive():
    roots=['a','b','isolated'];base=req([*(d(n) for n in roots),d('c','generated'),d('d','generated')],[s('a',['a','b'],['c']),s('z',['c'],['d'])],['a','c'])
    unicode=req([d('root'),d('\uE000','generated'),d('𐀀','generated'),d('out','generated'),d('\ufeff'),d('x\x00y')],[s('\uE000',['root'],['\uE000']),s('𐀀',['root'],['𐀀']),s('finish',['𐀀','\uE000'],['out'])],['root','\ufeff'])
    edge_ds=[d(f'd{i:03}') for i in range(256)];edge_steps=[s(f's{i:02}',[v['dataset_id'] for v in edge_ds],[]) for i in range(16)]
    fixed=[
      ('isolated-seed',req([d('seed'),d('other')],[],['seed'])),('single-chain',chain(6)),
      ('typed-overlap-and-multi-ancestor',base),('astral-tie-and-nul',unicode),
      ('zero-input-output-steps',req([d('a'),d('b','generated')],[s('a',[],['b']),s('noop',[],[])],['a','b'])),
      ('512-nodes-each',req([d(f'd{i:03}') for i in range(512)],[s(f's{i:03}',[],[]) for i in range(512)],['d000'])),
      ('4096-edges',req(edge_ds,edge_steps,['d000','d255'])),
      ('32-changes',req([d(str(i)) for i in range(32)],[],[str(i) for i in range(32)])),
      ('identifier-bound',req([d('😀'*256)],[],['😀'*256])),
      ('witness-node-near-limit',chain(222))
    ]
    for name,x in fixed:yield name,'fixed',canon(x,False)
    b=canon(req([d('seed')],[],['seed']));yield 'exact-byte-bound','fixed',b+b' '*(MAX-len(b))
    rng=random.Random(1720261231)
    for i in range(128):
        prefix=f'{i:03}-'
        suffixes=['a','b','é','e\u0301','雪','\uE000','𐀀','😀','x\x00y','\ufeff']
        ds=[d(prefix+suffixes[j]) for j in range(rng.randrange(1,5))]
        ss=[]
        for j in range(rng.randrange(0,12)):
            prior=[x['dataset_id'] for x in ds]
            outs=[prefix+f'g{j}-{k}-{rng.choice(suffixes)}' for k in range(rng.randrange(0,3))]
            ins=rng.sample(prior,rng.randrange(0,min(5,len(prior))+1))
            step=prefix+f's{j}-{rng.choice(suffixes)}'
            if j==0 and rng.randrange(2)==0:step=prior[0]
            ss.append(s(step,ins,outs))
            ds.extend(d(x,'generated') for x in outs)
        seeds=rng.sample([x['dataset_id'] for x in ds],rng.randrange(1,min(5,len(ds))+1))
        rng.shuffle(ds);rng.shuffle(ss)
        yield f'generated-{i:03}','generated',canon(req(ds,ss,seeds),i%2==0)
def negative():
    good=canon(req([d('a')],[],['a']))
    cases=[
     ('duplicate-dataset',req([d('a'),d('a')],[],['a'])),
     ('duplicate-step',req([d('a')],[s('x',[],[]),s('x',[],[])],['a'])),
     ('duplicate-ref',req([d('a')],[s('x',['a','a'],[])],['a'])),
     ('unknown-ref',req([d('a')],[s('x',['missing'],[])],['a'])),
     ('multiple-producers',req([d('g','generated')],[s('a',[],['g']),s('b',[],['g'])],['g'])),
     ('external-produced',req([d('a')],[s('x',[],['a'])],['a'])),
     ('generated-unproduced',req([d('g','generated')],[],['g'])),
     ('cycle',req([d('g','generated')],[s('x',['g'],['g'])],['g'])),
     ('multi-cycle',req([d('x','generated'),d('y','generated')],[s('a',['x'],['y']),s('b',['y'],['x'])],['x'])),
     ('unknown-change',req([d('a')],[],['missing'])),
     ('duplicate-change',req([d('a')],[],['a','a'])),
     ('no-changes',req([d('a')],[],[])),
     ('wrong-before',{'datasets':[d('a')],'steps':[],'changes':[{**c('a'),'before_sha256':'0'*64}]}),
     ('unchanged-digest',{'datasets':[d('a')],'steps':[],'changes':[{**c('a'),'after_sha256':c('a')['before_sha256']}]}),
     ('invalid-digest',{'datasets':[{**d('a'),'sha256':'a'*64+'\n'}],'steps':[],'changes':[c('a')]}),
     ('too-many-datasets',req([d(f'd{i}') for i in range(513)],[],['d0'])),
     ('too-many-steps',req([d('a')],[s(f's{i}',[],[]) for i in range(513)],['a'])),
     ('too-many-refs',req([d(str(i)) for i in range(257)],[s('s',[str(i) for i in range(257)],[])],['0'])),
     ('too-many-edges',req([d(str(i)) for i in range(256)],[s(f's{i}',[str(j) for j in range(256)],[]) for i in range(16)]+[s('extra',['0'],[])],['0'])),
     ('too-many-changes',req([d(str(i)) for i in range(33)],[],[str(i) for i in range(33)])),
     ('identifier-overflow',req([d('x'*257)],[],['x'*257])),
     ('python-blank',{'datasets':[{**d('x'),'dataset_id':'\u001c\u0085'}],'steps':[],'changes':[c('x')]}),
     ('witness-node-overflow',chain(223)),('output-byte-overflow',chain(60,True)),
    ]
    for name,x in cases:yield name,canon(x,False)
    for name,raw in [('duplicate-key',b'{"datasets":[],"datasets":[],"steps":[],"changes":[]}'),
       ('escaped-duplicate-key',b'{"datasets":[],"\\u0064atasets":[],"steps":[],"changes":[]}'),
       ('number',b'{"datasets":1,"steps":[],"changes":[]}'),('invalid-json',good+b'!'),
       ('invalid-utf8',b'\xff'),('bom',b'\xef\xbb\xbf'+good),
       ('oversize',good+b' '*(MAX+1-len(good))),('surrogate-id',good.replace(b'"dataset_id":"a"',b'"dataset_id":"\\ud800"'))]:
        yield name,raw
def cli(node,raw):
    return subprocess.run([node,str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=120,
       env={'PATH':os.defpath,'LC_ALL':'C.UTF-8','TZ':'UTC'})
def run():
    check_pins();sys.path.insert(0,str(ROOT))
    from portable_lattice.l17.impact.lineage_impact import impact as py_impact
    node=shutil.which('node');check(bool(node));version=subprocess.run([node,'--version'],capture_output=True,check=True,timeout=5).stdout.decode().strip()
    cases=[]
    for name,group,raw in positive():
        spec=json.loads(raw);expected=canon(py_impact(**spec))+b'\n';p=cli(node,raw)
        exact=p.returncode==0 and not p.stderr and p.stdout==expected
        paths,nodes=oracle(spec,json.loads(p.stdout)) if p.returncode==0 and p.stdout else (0,0)
        cases.append({'id':name,'group':group,'input_sha256':sha(raw),'input_bytes':len(raw),'python_stdout_sha256':sha(expected),
            'node_stdout_sha256':sha(p.stdout),'node_exit':p.returncode,'exact_match':exact,'independent_shortest_paths':paths,
            'independent_witness_nodes':nodes,'passed':exact})
    for name,raw in negative():
        n=cli(node,raw)
        p=subprocess.run([sys.executable,'-B','-m','portable_lattice.l17.impact.lineage_impact'],cwd=ROOT,input=raw,capture_output=True,timeout=120,
          env={'PATH':os.defpath,'LC_ALL':'C.UTF-8','TZ':'UTC'})
        passed=n.returncode==p.returncode==2 and not n.stdout and not p.stdout and n.stderr==p.stderr
        cases.append({'id':name,'group':'negative','input_sha256':sha(raw),'input_bytes':len(raw),'node_exit':n.returncode,'python_exit':p.returncode,
           'node_stdout_bytes':len(n.stdout),'python_stdout_bytes':len(p.stdout),'node_stderr_sha256':sha(n.stderr),'python_stderr_sha256':sha(p.stderr),'passed':passed})
    counts={g:sum(c['group']==g for c in cases) for g in ('fixed','generated','negative')}
    counts.update(node_cli_invocations=len(cases),passed=sum(c['passed'] for c in cases),failed=sum(not c['passed'] for c in cases),
       independent_shortest_paths=sum(c.get('independent_shortest_paths',0) for c in cases),independent_witness_nodes=sum(c.get('independent_witness_nodes',0) for c in cases))
    result={'schema':'lattice-l17-c-js-lineage-parity-v1','claim_comment':8245394307,'node_runtime':version,'python_runtime':sys.version.split()[0],
         'source_pins':{n:{'sha256':h,'git_blob_sha1':g,'bytes':size} for n,(h,g,size) in PINS.items()},'counts':counts,'cases':cases}
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0 if counts['failed']==0 else 2
if __name__=='__main__':raise SystemExit(run())
