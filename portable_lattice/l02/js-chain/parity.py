"""Fixed root compare/replay CLI chain reference and typed multiset oracle."""
import collections,hashlib,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PINS={'portable_lattice/l02/js-replay/replay.mjs':'ef1ed34a03559a0bcd894604908eb5085e535e1828109e934b7c8898defb549c','portable_lattice/l02/multiset_delta.py':'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347','portable_lattice/l02/replay/replay_delta.py':'7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'}
def enc(x,ascii=False):return json.dumps(x,sort_keys=True,ensure_ascii=ascii,allow_nan=False,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(x):return sha(enc(x))
def node(raw):return subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=45)
def counter(rows):return collections.Counter(enc(r) for r in rows)
def multiset(rows):return sha(b'['+b','.join(sorted(enc(r) for r in rows))+b']')
def snap(id,rows):return dict(snapshot_id=id,rows=rows)
def request(snapshots,keys=['id']):return dict(key_fields=keys,snapshots=snapshots)
def run():
    for p,h in PINS.items():assert sha((ROOT/p).read_bytes())==h
    rng=random.Random(20270107);counts=collections.Counter();receipts=[]
    def pcompare(b,a,k):
        counts['python_compare_calls']+=1
        p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l02/multiset_delta.py')],cwd=ROOT,input=enc(dict(before=b,after=a,key_fields=k)),capture_output=True,timeout=45)
        assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
        return json.loads(p.stdout)
    def preplay(b,k,d):
        counts['python_replay_calls']+=1
        raw=enc(dict(before=b,key_fields=k,report=d))
        p=subprocess.run([sys.executable,'-B','-m','portable_lattice.l02.replay.replay_delta'],cwd=ROOT,input=raw,capture_output=True,timeout=45)
        assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
        proof=json.loads(p.stdout);assert proof.pop('request_sha256')==sha(raw)
        return proof
    def tally(d):return {k:d[k] for k in ['rows_before','rows_after','unchanged_rows','removed_rows','added_rows','duplicate_key_groups','unique_changed_groups']}
    def reference(q,r):
        rows=[s['rows'] for s in q['snapshots']];k=q['key_fields'];cursor=rows[0]
        assert r['snapshot_summaries']==[dict(position=i,snapshot_id_sha256=digest(s['snapshot_id']),row_count=len(s['rows']),row_multiset_sha256=multiset(s['rows'])) for i,s in enumerate(q['snapshots'])]
        grossA=grossR=grossU=0;backs=[];forwards=[]
        for i,(b,a) in enumerate(zip(rows,rows[1:])):
            f=pcompare(b,a,k);back=pcompare(a,b,k);backs.append(back);forwards.append(f)
            proof=preplay(cursor,k,f);assert proof['inverse_verified'] and counter(proof['target'])==counter(a) and counter(proof['inverse'])==counter(b)
            stage=r['adjacent'][i];assert stage['before_position']==i and stage['after_position']==i+1 and stage['forward_report_sha256']==digest(f) and stage['inverse_report_sha256']==digest(back) and stage['forward_replay_sha256']==digest(proof)
            assert stage['counts']==tally(f) and stage['actual_target_verified'] and stage['actual_inverse_verified']
            # Independent raw canonical row Counter intersection, distinct from keyed matching.
            bc,ac=counter(b),counter(a);n=sum((bc&ac).values())
            assert f['unchanged_rows']==n and f['added_rows']==len(a)-n and f['removed_rows']==len(b)-n
            grossA+=len(a)-n;grossR+=len(b)-n;grossU+=n;cursor=proof['target'];counts['adjacent_oracle_steps']+=1
        assert counter(cursor)==counter(rows[-1]) and r['final_multiset_sha256']==multiset(cursor)
        for i in range(len(backs)-1,-1,-1):
            proof=preplay(cursor,k,backs[i]);assert counter(proof['target'])==counter(rows[i]) and counter(proof['inverse'])==counter(rows[i+1])
            assert r['adjacent'][i]['reverse_replay_sha256']==digest(proof) and r['adjacent'][i]['cumulative_reverse_step_verified'];cursor=proof['target']
        assert counter(cursor)==counter(rows[0]) and r['first_multiset_sha256']==multiset(cursor)
        direct=pcompare(rows[0],rows[-1],k);p=preplay(rows[0],k,direct)
        assert counter(p['target'])==counter(rows[-1]) and counter(p['inverse'])==counter(rows[0])
        assert r['direct']==dict(report_sha256=digest(direct),replay_sha256=digest(p),counts=tally(direct))
        bc,ac=counter(rows[0]),counter(rows[-1]);n=sum((bc&ac).values());da=len(rows[-1])-n;dr=len(rows[0])-n
        assert r['counts']==dict(snapshots=len(rows),adjacent_steps=len(rows)-1,total_supplied_rows=sum(map(len,rows)),gross_added_rows=grossA,gross_removed_rows=grossR,gross_unchanged_rows=grossU,direct_added_rows=da,direct_removed_rows=dr,transient_canceled_add_remove_pairs=grossA-da)
        assert grossA-da==grossR-dr>=0 and grossA-grossR==len(rows[-1])-len(rows[0])
        for k in ['supplied_order_only','cumulative_forward_verified','cumulative_reverse_verified','net_direct_replay_verified','conservation_verified']:assert r[k] is True
        for k in ['temporal_truth_verified','source_completeness_verified','hashes_assure_privacy','raw_values_emitted','row_order_preserved']:assert r[k] is False
        h=dict(r);assert h.pop('ledger_sha256')==digest(h)
    def pair(label,q):
        raw=enc(q);n=node(raw);assert n.returncode==0 and not n.stderr,(label,n.stderr)
        result=json.loads(n.stdout);reference(q,result);counts['accepted']+=1
        receipts.append(dict(case=label,kind='accepted',request_sha256=sha(raw),ledger_sha256=result['ledger_sha256'],node_stdout_sha256=sha(n.stdout)));return result
    pair('fixture',json.loads((HERE/'example.json').read_bytes()))
    pair('empty',request([snap('a',[]),snap('b',[])]))
    pair('cancel twice',request([snap(str(i),[{'id':1},{'id':True}] if i%2==0 else [{'id':2},{'id':True}]) for i in range(5)]))
    pair('composite and absent/null',request([snap('a',[{'id':1,'k':'a','v':None}]),snap('b',[{'id':1,'k':'a'}]),snap('c',[{'id':1,'k':'a','v':None}])],['id','k']))
    pair('max 16 snapshots and 8000 rows',request([snap(str(i),[{'id':j,'v':i%2} for j in range(500)]) for i in range(16)]))
    pair('max 1000 rows',request([snap('a',[{'id':i} for i in range(1000)]),snap('b',[{'id':i} for i in range(1,1001)])]))
    pair('safe integers',request([snap('é'*64,[{'id':2**53-1}]),snap('b',[{'id':-(2**53-1)}])]))
    for i in range(60):
        keys=['id','k'] if i%3==0 else ['id'];snaps=[]
        for j in range(rng.randrange(2,5)):
            rows=[]
            for _ in range(rng.randrange(0,12)):
                r={'id':rng.choice([True,False,0,1,'0','1','é','𐀀'])}
                if 'k' in keys:r['k']=rng.choice([True,0,'0'])
                if rng.random()<.8:r['v']=rng.choice([None,False,True,0,1,'','µ'])
                rows.append(r)
                if rng.random()<.3:rows.append(dict(r))
            snaps.append(snap(str(j),rows))
        q=request(snaps,keys);r=pair(f'generated-{i:03}',q)
        if i<10:
            for s in snaps:rng.shuffle(s['rows'])
            assert pair(f'permutation-{i:03}',q)==r;counts['permutations']+=1
    base=request([snap('a',[{'id':1}]),snap('b',[])])
    raw=enc(base);n=node(raw+b' '*(4194304-len(raw)));assert n.returncode==0 and not n.stderr;reference(base,json.loads(n.stdout));counts['accepted']+=1
    receipts.append(dict(case='exact raw cap',kind='accepted',request_sha256=sha(raw+b' '*(4194304-len(raw))),ledger_sha256=json.loads(n.stdout)['ledger_sha256'],node_stdout_sha256=sha(n.stdout)))
    bad=[b'{}',b'{"snapshots":[],"snapshots":[]}',b'\xff',b' '*4194305,
         raw.replace(b'"id":1',b'"id":1.0'),raw.replace(b'"id":1',b'"id":1e0'),raw.replace(b'"id":1',b'"id":9007199254740992'),
         enc(request([snap('a',[])])),enc(request([snap(str(i),[]) for i in range(17)])),enc(request([snap('a',[]),snap('a',[])])),
         enc(request([snap(' ',[]),snap('b',[])])),enc(request([snap('é'*65,[]),snap('b',[])])),enc(request([snap('a',[{'id':None}]),snap('b',[])])),
         enc(request([snap('a',[{'v':1}]),snap('b',[])])),enc(request([snap('a',[{'id':1,'v':[]}]),snap('b',[])])),
         enc(request([snap('a',[{'id':1}]*1001),snap('b',[])])),enc(request([snap(str(i),[{'id':j} for j in range(1000)]) for i in range(9)])),
         enc(request([snap(str(i),[{'id':j,'v':'x'*4096} for j in range(40)]) for i in range(16)])),
         enc(request([snap('a',[{'id':i,'v':'x'*4000} for i in range(150)]),snap('b',[]),snap('c',[{'id':i,'v':'x'*4000} for i in range(150)])])),
         enc(request([snap('a',[]),snap('b',[])],['id','id']))]
    for i,raw in enumerate(bad):
        n=node(raw);assert n.returncode==2 and not n.stdout and json.loads(n.stderr)['error']['code']=='INVALID_INPUT',(i,n)
        counts['node_only_refused']+=1;receipts.append(dict(case=f'node-refused-{i:03}',kind='node_only_refused',request_sha256=sha(raw),node_exit=n.returncode,node_stderr_sha256=sha(n.stderr)))
    return dict(schema='pocket.lattice.l02.js_chain_reference.v1',counts=dict(counts),case_count=len(receipts),cases=receipts)
if __name__=='__main__':sys.stdout.buffer.write(enc(run(),True)+b'\n')
