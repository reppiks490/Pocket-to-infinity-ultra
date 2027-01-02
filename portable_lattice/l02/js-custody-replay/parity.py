"""Actual fixed Python custody split + E07 CLI, Node inventory consumer."""
import base64,collections,copy,hashlib,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PINS={'portable_lattice/l16/js-custody/custody.mjs':'e8cb08d6d7002f1053bf2d5dc1f6efa562de23a0340c41a0fcea59cfa2900571','portable_lattice/l16/js-quarantine/quarantine.mjs':'b4251d986f98713a642fa2c26e26083c9af22fda2043d3bf116c98bf0b5fa790','portable_lattice/l02/js-replay/replay.mjs':'ef1ed34a03559a0bcd894604908eb5085e535e1828109e934b7c8898defb549c','portable_lattice/l02/e07/custody_replay.py':'b884c420d98e326bfd522908c091486cf25455c91adc7ee98a12f89f192c41bc','portable_lattice/l16/custody/custody.py':'f9f31f0d8aee130ace008b42101a0a04a99f2afa4653a3dd367856857bb49b83','portable_lattice/l16/quarantine.py':'7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0','portable_lattice/l02/multiset_delta.py':'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347','portable_lattice/l02/replay/replay_delta.py':'7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'}
def enc(v,ascii=True):return json.dumps(v,sort_keys=True,ensure_ascii=ascii,allow_nan=False,separators=(',',':')).encode()
def b64(raw):return base64.b64encode(raw).decode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def py(module,raw):return subprocess.run([sys.executable,'-B','-m',module],cwd=ROOT,input=raw,capture_output=True,timeout=40)
def node(raw):return subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
def split(raw):
    r=py('portable_lattice.l16.custody.custody',enc(dict(operation='split',source_base64=b64(raw))))
    assert r.returncode==0 and not r.stderr,(r.stdout,r.stderr)
    return json.loads(r.stdout)
def rawrows(rows):return b'\n'.join(enc(x,False) for x in rows)+ (b'\n' if rows else b'')
def oracle(q,r,braw,araw):
    b=[r['record'] for r in q['before_inventory']['receipt']['accepted']]
    a=[r['record'] for r in q['after_inventory']['receipt']['accepted']]
    def counter(rows):return collections.Counter(enc(row,False) for row in rows)
    bc,ac=counter(b),counter(a);n=sum((bc&ac).values())
    counts=r['delta']['counts'];assert (counts['rows_before'],counts['rows_after'],counts['unchanged_rows'],counts['removed_rows'],counts['added_rows'])==(len(b),len(a),n,len(b)-n,len(a)-n)
    def digest(c):return sha(b'['+b','.join(x for x in sorted(c) for _ in range(c[x]))+b']')
    rr=r['replay'];assert rr['original_accepted_before_multiset_sha256']==rr['inverse_multiset_sha256']==digest(bc)
    assert rr['actual_accepted_after_multiset_sha256']==rr['reconstructed_target_multiset_sha256']==digest(ac)
    assert r['custody']['before']['source_sha256']==sha(braw) and r['custody']['after']['source_sha256']==sha(araw)
    assert r['inverse_verified'] and r['target_matches_actual_accepted_after'] and not r['raw_values_emitted']
def run():
    for p,h in PINS.items():assert sha((ROOT/p).read_bytes())==h
    rng=random.Random(20270104);counts=collections.Counter();receipt=[]
    def pair(label,b,a,keys=['id'],policy='strict',kind='valid'):
        q=dict(before_inventory=split(b),after_inventory=split(a),key_fields=keys,policy=policy)
        raw=enc(q);pr=enc(dict(before_base64=b64(b),after_base64=b64(a),key_fields=keys,policy=policy))
        n=node(raw);p=py('portable_lattice.l02.e07.custody_replay',pr)
        output=None
        if kind=='valid':
            assert n.returncode==p.returncode==0 and not n.stderr and not p.stderr,(label,n.stderr,p.stderr)
            x,y=json.loads(n.stdout),json.loads(p.stdout)
            assert x['request_sha256']==sha(raw) and y['request_sha256']==sha(pr)
            assert x['schema']=='pocket.lattice.e07.inventory_custody_inverse_replay.v1'
            assert y['schema']=='pocket.lattice.e07.raw_custody_inverse_replay.v1'
            for z in [x,y]:del z['schema'];del z['request_sha256']
            for v in y['custody'].values():del v['rejected_lines']
            assert x==y,(label,x,y);oracle(q,x,b,a);counts['oracle']+=1;output=sha(enc(x))
        elif kind=='strict':
            assert n.returncode==p.returncode==2 and n.stdout==p.stdout==b'',(label,n,p)
            x,y=json.loads(n.stderr),json.loads(p.stderr)
            for v in y['custody'].values():del v['rejected_lines']
            assert x==y and x['error']['code']=='QUARANTINE_REJECTED' and 'delta' not in x
        elif kind=='both_refuse':
            assert n.returncode==p.returncode==2 and n.stdout==p.stdout==b'',(label,n,p)
            assert json.loads(n.stderr)['error']['code']==json.loads(p.stderr)['error']['code']=='INVALID_INPUT'
        elif kind=='restricted':
            assert n.returncode==2 and not n.stdout and p.returncode==0 and not p.stderr,(label,n,p)
            assert json.loads(n.stderr)['error']['code']=='INVALID_INPUT'
        else:raise AssertionError(kind)
        counts[kind]+=1
        receipt.append(dict(case=label,kind=kind,before_source_sha256=sha(b),after_source_sha256=sha(a),node_request_sha256=sha(raw),python_request_sha256=sha(pr),node_exit=n.returncode,python_exit=p.returncode,projected_output_sha256=output,node_stdout_sha256=sha(n.stdout),python_stdout_sha256=sha(p.stdout),node_stderr_sha256=sha(n.stderr),python_stderr_sha256=sha(p.stderr)))
        return q
    pair('empty',b'',b'')
    pair('typed duplicate',b'{"id":true,"v":null}\n{"id":1,"v":null}\n{"id":1,"v":null}\n',b'{"id":1,"v":null}\n{"id":true,"v":false}\n{"id":1}')
    pair('composite',rawrows([{'id':'|','k':'x','v':'é'},{'id':'x','k':'|'}]),rawrows([{'id':'|','k':'x','v':'𐀀'}]),['id','k'])
    pair('rejected partial',b'{"id":1}\r\n\n\xff\n{"id":2,"v":[]}\n',b'{"id":2}',policy='accepted-only')
    pair('strict gate',b'{"id":1}\n\n',b'{"id":2}',kind='strict')
    pair('max rows',rawrows([{'id':i} for i in range(1000)]),rawrows([{'id':i} for i in range(1,1001)]))
    pair('max source bytes',b'x'*(512*1024),b'',policy='accepted-only')
    pair('max safe ints',rawrows([{'id':2**53-1,'v':-(2**53-1)}]),rawrows([{'id':2**53-1,'v':0}]))
    for i in range(100):
        keys=['id','k'] if i%3==0 else ['id'];policy='accepted-only' if i%4==0 else 'strict'
        def rows():
            out=[]
            for _ in range(rng.randrange(10)):
                r={'id':rng.choice([True,False,0,1,'0','1','é','𐀀','__proto__'])}
                if 'k' in keys:r['k']=rng.choice([0,True,'0'])
                if rng.random()<.7:r['v']=rng.choice([None,False,0,1,'', 'μ'])
                out.append(r)
                if rng.random()<.3:out.append(dict(r))
            raw=rawrows(out)
            if policy=='accepted-only' and rng.random()<.8:raw+=rng.choice([b'\n',b'\xff\n',b'{"x":null,"x":0}\n'])
            return raw
        pair(f'generated-{i:03}',rows(),rows(),keys,policy)
    for label,b,a,k in [('missing key',b'{"v":1}',b'', ['id']),('null key',b'{"id":null}',b'', ['id']),('unsafe integer',b'{"id":9007199254740992}',b'', ['id']),('too many rows',rawrows([{'id':i} for i in range(1001)]),b'', ['id']),('source over cap',b'x'*(512*1024+1),b'', ['id']),('duplicate key fields',b'{"id":1}',b'', ['id','id']),('long scalar',rawrows([{'id':1,'v':'a'*4097}]),b'', ['id'])]:
        pair(label,b,a,k,kind='both_refuse')
    for label,b in [('real',b'{"id":1,"v":1.0}'),('real key',b'{"id":1.0}'),('exponent',b'{"id":1,"v":1e0}'),('negative integer zero',b'{"id":1,"v":-0}')]:
        pair(label,b,b,kind='restricted')
    # JS-only inventory-envelope/tamper controls, not a raw-E07 parity claim.
    q=dict(before_inventory=split(b'{"id":1}\n'),after_inventory=split(b'{"id":2}'),key_fields=['id'],policy='strict')
    bad=[b'{}',b'{"before_inventory":{},"before_inventory":{}}',b'\xff',b' '*16777217,enc(q).replace(b'"record":{"id":1}',b'"record":{"id":1.0}'),enc(q).replace(b'"record":{"id":1}',b'"record":{"id":1e0}'),enc(q).replace(b'"record":{"id":1}',b'"record":{"id":-0}')]
    for k in ['digest','classification','count','record','base64','source','ordinal','pin']:
        x=copy.deepcopy(q);i=x['before_inventory']
        if k=='digest':i['lines'][0]['sha256']='0'*64
        if k=='classification':i['lines'][0]['classification']='rejected'
        if k=='count':i['receipt']['counts']['accepted']=2
        if k=='record':i['receipt']['accepted'][0]['record']['id']=True
        if k=='base64':i['lines'][0]['base64']='AAAA'
        if k=='source':i['source_sha256']='0'*64
        if k=='ordinal':i['lines'][0]['ordinal']=2
        if k=='pin':i['reviewed_parent_sha256']='0'*64
        bad.append(enc(x))
    for idx,raw in enumerate(bad):
        n=node(raw);assert n.returncode==2 and not n.stdout and json.loads(n.stderr)['error']['code']=='INVALID_INPUT',(idx,n)
        counts['node_only_refuse']+=1
        receipt.append(dict(case=f'node-only-{idx:03}',kind='node_only_refuse',node_request_sha256=sha(raw),node_exit=n.returncode,node_stdout_sha256=sha(n.stdout),node_stderr_sha256=sha(n.stderr)))
    return dict(schema='pocket.lattice.e07.js_inventory_consumer_parity.v1',counts=dict(counts),case_count=len(receipt),cases=receipt)
if __name__=='__main__':sys.stdout.buffer.write(enc(run())+b'\n')
