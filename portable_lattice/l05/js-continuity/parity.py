"""Fixed paired CLI replay; no dynamic dispatch or external calls."""
import json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def pair(raw,good=True):
    p=subprocess.run([sys.executable,'-B','-m','portable_lattice.l05.continuity.continuity'],cwd=ROOT,input=raw,capture_output=True,timeout=20)
    j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=20)
    if not good:
        assert p.returncode==j.returncode==2 and p.stdout==j.stdout==b'',(p,j)
        assert json.loads(p.stderr)==json.loads(j.stderr)
        return None
    assert p.returncode==j.returncode==0 and p.stderr==j.stderr==b'',(p,j)
    expected=json.loads(p.stdout)
    del expected['stage_hashes'];del expected['request_sha256']
    actual=json.loads(j.stdout)
    assert expected==actual,(expected,actual)
    return actual
def encode(q):return json.dumps(q,ensure_ascii=True,separators=(',',':')).encode()
def e(ent,seq,rid,d): return {'entity_id':ent,'sequence':seq,'revision_id':rid,'payload_sha256':d*64}
def w(ent,start,end):return {'entity_id':ent,'start':start,'end':end}
def brute(q,r):
    # Direct set identities and per-row linear membership, independently counts partitions.
    b={tuple(x[k] for k in ('entity_id','sequence','revision_id','payload_sha256')) for x in q['before']}
    a={tuple(x[k] for k in ('entity_id','sequence','revision_id','payload_sha256')) for x in q['after']}
    c=r['counts'];assert c['retained']==len(a&b)
    miss=sum(any(w['entity_id']==x[0] and w['start']<=x[1]<=w['end'] for w in q['after_windows']) for x in b-a)
    assert c['missing_in_overlap']==miss and c['outside_later_window']==len(b-a)-miss
    for rows,windows,stage in [(q['before'],q['before_windows'],r['before_audit']),(q['after'],q['after_windows'],r['after_audit'])]:
        for rep in stage['entities']:
            if rep['end']-rep['start']>100:continue
            missing=set(range(rep['start'],rep['end']+1))-{x['sequence'] for x in rows if x['entity_id']==rep['entity_id']}
            assert missing=={i for s,t in rep['missing_ranges'] for i in range(s,t+1)}
def run():
    rng=random.Random(20261231)
    valid=0;refused=0;oracle=0
    q=json.loads((HERE/'example.json').read_bytes());pair(encode(q));valid+=1
    for _ in range(120):
        q={}
        for rows,windows in [('before','before_windows'),('after','after_windows')]:
            q[rows]=[];q[windows]=[]
            for ent in ['a','𐀀','\ue000']:
                if rng.random()<.18:continue
                start=rng.randint(1,4);end=rng.randint(start,8)
                q[windows].append(w(ent,start,end))
                for __ in range(rng.randrange(12)):
                    row=e(ent,rng.randint(start,end),rng.choice(['r1','r2','r3','𐀀','\ue000']),rng.choice('abc'))
                    q[rows].append(row)
                    if rng.random()<.2:q[rows].append(row.copy())
            rng.shuffle(q[rows]);rng.shuffle(q[windows])
        brute(q,pair(encode(q)));valid+=1;oracle+=1
    n=2**53-1
    for q in [
        dict(before=[e('x',1,'r','a')],after=[e('x',n,'z','b')],before_windows=[w('x',1,n)],after_windows=[w('x',n,n)]),
        dict(before=[],after=[],before_windows=[],after_windows=[]),
        dict(before=[],after=[],before_windows=[w('x',1,n)],after_windows=[w('x',1,n)]),
        dict(before=[e('x',i,str(i),'a') for i in range(1,10001)],after=[],before_windows=[w('x',1,10000)],after_windows=[]),
        dict(before=[e('x',1,'r','a')]*10000,after=[e('x',1,'r','a')],before_windows=[w('x',1,1)],after_windows=[w('x',1,1)])]:
        pair(encode(q));valid+=1
    template=dict(before=[e('x',1,'r','a')],after=[],before_windows=[w('x',1,1)],after_windows=[])
    for raw in [b'{}',b'{"before":[],"before":[]}',b'{"a":1.0}',b'{"a":NaN}',b'\xff',b' '*4194305,encode(template).replace(b'"sequence":1',b'"sequence":1e0'),encode(template).replace(b'"sequence":1',b'"sequence":true'),encode(template).replace(b'"sequence":1',b'"sequence":9007199254740992'),encode(template).replace(b'"sequence":1',b'"sequence":2'),encode(template).replace(b'"revision_id":"r"',b'"revision_id":"\\ud800"'),encode(template).replace(b'"revision_id":"r"',b'"revision_id":" "'),encode(template).replace(b'a'*64,b'a'*64+b'\\n'),encode(dict(template,before_windows=[])),encode(dict(template,before_windows=[w('x',1,1)]*2)),encode(dict(template,before=[template['before'][0]]*10001))]:
        pair(raw,False);refused+=1
    print(json.dumps(dict(valid_pairs=valid,refused_pairs=refused,independent_brute_cases=oracle,total_pairs=valid+refused),sort_keys=True))
if __name__=='__main__':run()
