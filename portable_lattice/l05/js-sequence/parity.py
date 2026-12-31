"""Fixed actual Python/Node single-snapshot sequence audit and independent oracle."""
import collections,hashlib,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PIN='d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5'
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def e(seq,rid=None,d='a',ent='x'):return dict(entity_id=ent,sequence=seq,revision_id=rid or 'r'+str(seq),payload_sha256=d*64)
def w(start,end,ent='x'):return dict(entity_id=ent,start=start,end=end)
def key(row):return (row['entity_id'],row['sequence'],row['revision_id'],row['payload_sha256'])
def row(t):return dict(zip(('entity_id','sequence','revision_id','payload_sha256'),t))
def oracle(q,r):
    c=collections.Counter(key(x) for x in q['events']);coords=collections.defaultdict(list);byid=collections.defaultdict(list)
    for t in sorted(c):coords[t[:2]].append(t);byid[t[2]].append(t)
    ids={rid for rid,rows in byid.items() if len(rows)>1}
    assert r['revision_id_conflicts']==[dict(revision_id=rid,events=[row(t) for t in byid[rid]]) for rid in sorted(ids)]
    assert r['duplicate_events']==[dict(event=row(t),extra_count=c[t]-1) for t in sorted(c) if c[t]>1]
    explicit='windows'in q
    bounds={v['entity_id']:(v['start'],v['end']) for v in q['windows']} if explicit else {t[0]:(1,max(v[1] for v in coords if v[0]==t[0])) for t in coords}
    assert r['window_mode']==('explicit' if explicit else 'observed_end')
    reports=[];totalconf=totalrepeat=totalrev=0
    byent=collections.defaultdict(list)
    for ent,seq in coords:byent[ent].append(seq)
    for ent,(lo,hi) in sorted(bounds.items()):
        positions=sorted(byent[ent]);gaps=[];bad=[];evidence=[];repeats=[];reversions=[]
        # Complement via explicit interval endpoints; no expansion even around 2^53-1.
        for a,b in zip([lo-1]+positions,positions+[hi+1]):
            if b-a>1:gaps.append([a+1,b-1])
        for seq in positions:
            vals=coords[ent,seq];causes=[]
            if len(vals)>1:causes.append('SEQUENCE_CONFLICT')
            if any(t[2] in ids for t in vals):causes.append('REVISION_ID_CONFLICT')
            if causes:bad.append(seq);evidence.append(dict(sequence=seq,causes=causes,events=[row(t) for t in vals]))
        badset=set(bad)
        # Independent backward scan across adjacent unambiguous coordinates only.
        for seq in positions:
            if seq in badset:continue
            dig=coords[ent,seq][0][3];j=seq-1
            if (ent,j) not in coords or j in badset:continue
            if coords[ent,j][0][3]==dig:repeats.append(seq);continue
            while (ent,j) in coords and j not in badset:
                if coords[ent,j][0][3]==dig:
                    reversions.append(dict(sequence=seq,prior_sequence=j,payload_sha256=dig));break
                j-=1
        reports.append(dict(entity_id=ent,start=lo,end=hi,missing_ranges=gaps,conflicted_sequences=bad,conflict_evidence=evidence,repeated_digest_sequences=repeats,reversions=reversions))
        assert sum(b-a+1 for a,b in gaps)+len(positions)==hi-lo+1
        totalconf+=len(bad);totalrepeat+=len(repeats);totalrev+=len(reversions)
    assert reports==r['entities']
    assert r['counts']==dict(input=len(q['events']),distinct_events=len(c),identical_duplicates=len(q['events'])-len(c),observed_coordinates=len(coords),conflicted_coordinates=totalconf,repeated_digest=totalrepeat,reversions=totalrev)
    return len(reports)
def run():
    assert sha((ROOT/'portable_lattice/l05/revision_audit.py').read_bytes())==PIN
    counts=collections.Counter();cases=[];rng=random.Random(20270107)
    def pair(label,raw,good=True):
        p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l05/revision_audit.py')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        digest=None;actual=None
        if good:
            assert p.returncode==j.returncode==0 and p.stderr==j.stderr==b'',(label,p.stderr,j.stderr)
            actual=json.loads(j.stdout);assert enc(actual)==enc(json.loads(p.stdout)),label
            counts['independent_entity_reports']+=oracle(json.loads(raw),actual);counts['oracle_cases']+=1;digest=sha(enc(actual));counts['accepted']+=1
        else:
            assert p.returncode==j.returncode==2 and not p.stdout and not j.stdout and json.loads(p.stderr)==json.loads(j.stderr),(label,p,j);counts['refused']+=1
        cases.append(dict(case=label,request_sha256=sha(raw),canonical_output_sha256=digest,producer_exit=p.returncode,node_exit=j.returncode,producer_stdout_sha256=sha(p.stdout),node_stdout_sha256=sha(j.stdout),producer_stderr_sha256=sha(p.stderr),node_stderr_sha256=sha(j.stderr)))
        return actual
    n=2**53-1
    fixed=[
      ('fixture',json.loads((HERE/'example.json').read_bytes())),
      ('empty observed',dict(events=[])),('empty explicit',dict(events=[],windows=[])),
      ('empty sparse max',dict(events=[],windows=[w(1,n)])),
      ('max observed',dict(events=[e(n)])),
      ('max exact adjacent',dict(events=[e(n-2),e(n-1,d='b'),e(n)],windows=[w(n-2,n)])),
      ('repeat reversion barriers',dict(events=[e(1),e(2),e(3,d='b'),e(4),e(6,d='b'),e(7,'r7','c'),e(7,'other','a'),e(8,d='b')])),
      ('global collision duplicate',dict(events=[e(1,'same'),e(1,'same'),e(2,'same',ent='y')],windows=[w(1,1),w(1,2,'y')])),
      ('Unicode IDs',dict(events=[e(1,'𐀀',ent='𐀀'),e(1,'\ue000',ent='\ue000'),e(1,'x',ent='__proto__')])),
      ('max codepoint label',dict(events=[e(1,'𐀀'*256,ent='𐀀'*256)])),
      ('max event count',dict(events=[e(i) for i in range(1,10001)])),
      ('max identical copies',dict(events=[e(1)]*10000)),
      ('max windows',dict(events=[],windows=[w(1,n,str(i)) for i in range(10000)])),
    ]
    for label,q in fixed:pair(label,enc(q))
    raw=enc(dict(events=[]));pair('exact byte cap',raw+b' '*(4194304-len(raw)))
    for i in range(120):
        ents=['x','y','𐀀','\ue000','__proto__'];rows=[];windows=[]
        for ent in ents:
            if rng.random()<.2:continue
            lo=rng.randint(1,4);hi=rng.randint(lo,20);windows.append(w(lo,hi,ent))
            for _ in range(rng.randrange(15)):
                seq=rng.randint(lo,hi);v=e(seq,rng.choice(['r1','r2','r3',ent+str(seq)]),rng.choice('abc'),ent);rows.append(v)
                if rng.random()<.3:rows.append(v.copy())
        rng.shuffle(rows);rng.shuffle(windows);q=dict(events=rows)
        if i%2:q['windows']=windows
        r=pair(f'generated-{i:03}',enc(q))
        if i<30:
            rng.shuffle(rows);rng.shuffle(windows);assert pair(f'permutation-{i:03}',enc(q))==r;counts['permutations']+=1
    bad=[b'{}',b'[]',b'{"events":[],"events":[]}',b'\xff',b' '*4194305,
         enc(dict(events=[],windows=None)),enc(dict(events=[e(True)])),enc(dict(events=[e(0)])),enc(dict(events=[e(-1)])),enc(dict(events=[e(2**53)])),
         enc(dict(events=[e(1.0)])),enc(dict(events=[e(1)] )).replace(b'"sequence":1',b'"sequence":1e0'),
         enc(dict(events=[e(1,' ')])),enc(dict(events=[e(1,'𐀀'*257)])),enc(dict(events=[e(1,'\ud800')])),enc(dict(events=[dict(e(1),payload_sha256='A'*64)])),enc(dict(events=[dict(e(1),payload_sha256='a'*64+'\n')])),
         enc(dict(events=[e(1)]*10001)),enc(dict(events=[],windows=[w(1,1,str(i)) for i in range(10001)])),enc(dict(events=[],windows=[w(2,1)])),enc(dict(events=[],windows=[w(1,1),w(1,1)])),enc(dict(events=[e(2)],windows=[w(1,1)])),enc(dict(events=[e(1)],windows=[])),enc(dict(events={},windows=[])),enc(dict(events=[],extra=True)),enc(dict(events=[dict(e(1),extra=True)]))]
    for i,raw in enumerate(bad):pair(f'refused-{i:03}',raw,False)
    return dict(schema='pocket.lattice.l05.js_sequence_parity.v1',counts=dict(counts),case_count=len(cases),cases=cases)
if __name__=='__main__':sys.stdout.buffer.write(enc(run())+b'\n')
