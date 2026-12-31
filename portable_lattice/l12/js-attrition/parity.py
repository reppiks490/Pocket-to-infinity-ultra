"""Actual fixed Python and Node attrition CLI comparison, independent row histories."""
import collections,hashlib,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PIN='036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'
STATES=['eligible_observed','eligible_missing','ineligible','unknown'];OBS=STATES[0]
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def row(id,wave,eligible,observed):return dict(id=id,wave=wave,eligible=eligible,observed=observed)
def oracle(q,r):
    ids=sorted({r['id'] for r in q['records']});waves=q['waves'];index={(r['id'],r['wave']):r for r in q['records']}
    def state(pid,w):
        rec=index.get((pid,w))
        if rec is None:return 'unknown'
        return OBS if rec['observed'] else 'eligible_missing' if rec['eligible'] else 'ineligible'
    h={pid:[state(pid,w) for w in waves] for pid in ids};observed={pid:[i for i,s in enumerate(h[pid]) if s==OBS] for pid in ids}
    ever=sum(bool(v) for v in observed.values())
    assert r['counts']==dict(ids=len(ids),reported_records=len(index),eligible_ever_observed=ever,never_observed=len(ids)-ever)
    assert len(r['waves'])==len(waves) and len(r['transitions'])==len(waves)-1
    for i,(w,s) in enumerate(zip(waves,r['waves'])):
        counts={st:sum(h[pid][i]==st for pid in ids) for st in STATES};eligible=counts[OBS]+counts['eligible_missing']
        assert s['wave']==w and s['counts']==counts and s['eligible_denominator']==eligible and s['observed_fraction']==dict(numerator=counts[OBS],denominator=eligible)
        assert s['baseline_enrolled']==([p for p in ids if observed[p] and observed[p][0]==0] if i==0 else [])
        assert s['later_entrants']==([p for p in ids if observed[p] and observed[p][0]==i] if i>0 else [])
        returns=[];exits=[]
        for pid in ids:
            prior=[j for j in observed[pid] if j<i]
            if i in observed[pid] and prior and i-prior[-1]>1:
                last=prior[-1];returns.append(dict(id=pid,previous_observed_wave=waves[last],gap=[dict(wave=waves[j],state=h[pid][j]) for j in range(last+1,i)]))
            if i and h[pid][i-1]==OBS and h[pid][i]!=OBS:exits.append(dict(id=pid,to_state=h[pid][i]))
        assert s['returned']==returns and s['observation_exits']==exits
        if i:
            t=r['transitions'][i-1];matrix={a:{b:sum(h[p][i-1]==a and h[p][i]==b for p in ids) for b in STATES} for a in STATES}
            assert t==dict(from_wave=waves[i-1],to_wave=w,matrix=matrix)
    return len(waves)-1
def run():
    assert sha((ROOT/'portable_lattice/l12/attrition.py').read_bytes())==PIN
    counts=collections.Counter();cases=[];rng=random.Random(20270106)
    def pair(label,raw,good=True):
        p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l12/attrition.py')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        assert p.returncode==j.returncode==(0 if good else 2) and p.stderr==j.stderr==b'',(label,p,j)
        a,b=json.loads(p.stdout),json.loads(j.stdout);assert enc(a)==enc(b),(label,a,b)
        if good:counts['independent_transition_matrices']+=oracle(json.loads(raw),b);counts['valid']+=1;counts['oracle_cases']+=1
        else:counts['refused']+=1
        cases.append(dict(case=label,request_sha256=sha(raw),canonical_output_sha256=sha(enc(b)),producer_exit=p.returncode,node_exit=j.returncode,producer_stdout_sha256=sha(p.stdout),node_stdout_sha256=sha(j.stdout)))
        return b
    fixed=[
      ('fixture',json.loads((HERE/'example.json').read_bytes())),
      ('empty',dict(waves=['a'],records=[])),
      ('full gap distinctions',dict(waves=list('abcde'),records=[row('x','a',True,True),row('x','b',True,False),row('x','c',False,False),row('x','e',True,True),row('y','b',True,True)])),
      ('zero denom unknown/ineligible',dict(waves=['x','y'],records=[row('a','x',False,False),row('b','y',False,False)])),
      ('Unicode labels',dict(waves=['𐀀','\ue000'],records=[row('𐀀','𐀀',True,True),row('\ue000','𐀀',True,True),row('__proto__','\ue000',True,True)])),
      ('max label bytes',dict(waves=['é'*64],records=[row('é'*64,'é'*64,True,True)])),
      ('max wave count',dict(waves=[str(i) for i in range(64)],records=[row('a','0',True,True),row('a','63',True,True)])),
      ('max IDs',dict(waves=['a','b'],records=[row(str(i),'a',True,True) for i in range(1000)])),
      ('max records',dict(waves=[str(i) for i in range(16)],records=[row(str(i),str(j),True,(i+j)%2==0) for j in range(16) for i in range(1000)])),
    ]
    for label,q in fixed:pair(label,enc(q))
    raw=enc(dict(waves=['a'],records=[]));pair('exact byte cap',raw+b' '*(2097152-len(raw)))
    names=['x','y','z','é','𐀀','\ue000','__proto__']
    for i in range(120):
        waves=[str(j) for j in range(rng.randrange(1,9))];records=[]
        for pid in names:
            for w in waves:
                v=rng.randrange(4)
                if v<3:records.append(row(pid,w,v<2,v==0))
        rng.shuffle(records);q=dict(waves=waves,records=records);r=pair(f'generated-{i:03}',enc(q))
        if i<30:rng.shuffle(records);assert pair(f'permutation-{i:03}',enc(q))==r;counts['permutations']+=1
    invalid=[b'{}',b'[]',b'{"waves":["a"],"waves":["a"],"records":[]}',b'\xff',b'\xef\xbb\xbf{}',b' '*2097153,b'{"waves":["a"],"records":[}',b'{"waves":["a"],"records":NaN}',b'{"waves":["a"],"records":1e0}',b'{"waves":["a"],"records":-0}',b'{"waves":["a"],"records":1.0}']
    for q in [dict(waves=[],records=[]),dict(waves=[str(i) for i in range(65)],records=[]),dict(waves=['a','a'],records=[]),dict(waves=[' '],records=[]),dict(waves=['é'*65],records=[]),dict(waves=['\ud800'],records=[]),dict(waves=['a'],records=[row('x','b',True,True)]),dict(waves=['a'],records=[row('x','a',False,True)]),dict(waves=['a'],records=[row('x','a',True,None)]),dict(waves=['a'],records=[row('x','a',True,True)]*2),dict(waves=['a'],records=[row(str(i),'a',True,False) for i in range(1001)]),dict(waves=['a'],records=[row('x','a',True,False)]*16001),dict(waves=['a'],records=[dict(row('x','a',True,False),extra=False)]),dict(waves=['a'],records={}),dict(waves=['a'],records=[],extra=True)]:invalid.append(enc(q))
    for i,raw in enumerate(invalid):pair(f'refused-{i:03}',raw,False)
    return dict(schema='pocket.lattice.l12.js_attrition_parity.v1',counts=dict(counts),case_count=len(cases),cases=cases)
if __name__=='__main__':sys.stdout.buffer.write(enc(run())+b'\n')
