"""Fixed local synthetic evidence: literal native CLI + independent producer CLI."""
import ast,hashlib,json,pathlib,random,subprocess,sys,collections,os
HERE=pathlib.Path(__file__).resolve().parent
NATIVE=HERE/'reviewed-native'/'native_data.py'
ORIGINAL=HERE/'reviewed-original'/'multiset_delta.py'
def canonical(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def check_pins():
    pins=json.loads((HERE/'source-pins.json').read_bytes())
    assert set(pins)=={x.name for x in (HERE/'reviewed-native').iterdir() if x.is_file()}
    for name,pin in pins.items():
        b=(HERE/'reviewed-native'/name).read_bytes()
        assert len(b)==pin['bytes'] and sha(b)==pin['sha256']
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==pin['git_blob']
    assert pins['native_data.py']['git_blob']=='be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6'
    tree=ast.parse(NATIVE.read_text())
    literal=next(ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PINS' for t in x.targets))
    assert len(literal)==40 and all(pins[n]['sha256']==h for n,h in literal.items())
    sums={n:h for h,n in (x.split() for x in (NATIVE.parent/'SHA256SUMS').read_text().splitlines())}
    assert all(sums[n]==pins[n]['sha256'] for n in set(literal)|{'native_data.py'})
    assert ORIGINAL.read_bytes()==(NATIVE.parent/'multiset_delta.py').read_bytes()
    assert sha(ORIGINAL.read_bytes())=='b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347'
def request(before,after,key_fields=['id']):return dict(before=before,after=after,key_fields=key_fields)
def typed(v):
    if isinstance(v,float):return ('float',v.hex())
    return (type(v).__name__,v)
def rowkey(row):return tuple((k,typed(v)) for k,v in sorted(row.items()))
def independent(q,r):
    b=collections.defaultdict(collections.Counter);a=collections.defaultdict(collections.Counter)
    for source,rows in [(b,q['before']),(a,q['after'])]:
        for row in rows:source[tuple(typed(row[k]) for k in q['key_fields'])][rowkey(row)]+=1
    seen=set();total=[0,0,0]
    for g in r['groups']:
        k=tuple(typed(v) for v in g['key']);assert k not in seen;seen.add(k)
        bb,aa=b.get(k,collections.Counter()),a.get(k,collections.Counter())
        n=sum((bb&aa).values());bn=sum(bb.values());an=sum(aa.values())
        assert (g['before_count'],g['after_count'],g['unchanged_count'])==(bn,an,n)
        for label,expected in [('before_residual',bb-aa),('after_residual',aa-bb)]:
            actual=collections.Counter({rowkey(v['row']):v['count'] for v in g[label]});assert actual==expected
        duplicate=max(bn,an)>1
        status=('duplicate_unchanged' if bn==an==n else 'duplicate_delta') if duplicate else ('added_key' if not bn else 'removed_key' if not an else 'unique_unchanged' if n else 'unique_changed')
        assert g['status']==status
        if status!='unique_changed':assert g['changes']==[]
        else:
            left=dict(next(iter(bb)));right=dict(next(iter(aa)))
            assert [x['field'] for x in g['changes']]==sorted(k for k in left.keys()|right.keys() if left.get(k)!=right.get(k))
            for x in g['changes']:
                f=x['field'];assert x['before_present']==(f in left) and x['after_present']==(f in right)
                if f in left:assert typed(x['before_value'])==left[f]
                if f in right:assert typed(x['after_value'])==right[f]
        total[0]+=n;total[1]+=bn-n;total[2]+=an-n
    assert seen==b.keys()|a.keys()
    assert total==[r['unchanged_rows'],r['removed_rows'],r['added_rows']]
    assert len(q['before'])==total[0]+total[1] and len(q['after'])==total[0]+total[2]
def run():
    check_pins();receipt=[];rng=random.Random(20270101);valid=refused=oracle=permutations=0
    def pair(label,raw,good=True):
        nonlocal valid,refused,oracle
        n=subprocess.run([sys.executable,'-I','-B',str(NATIVE),'call','data.keyed_multiset_delta'],input=raw,capture_output=True,timeout=15,cwd=HERE,env={"PATH":os.environ["PATH"],"TZ":"UTC","LANG":"C.UTF-8"})
        p=subprocess.run([sys.executable,'-I','-B',str(ORIGINAL)],input=raw,capture_output=True,timeout=15,cwd=HERE,env={"PATH":os.environ["PATH"],"TZ":"UTC","LANG":"C.UTF-8"})
        if good:
            assert n.returncode==p.returncode==0 and n.stderr==p.stderr==b'',(label,n.stderr,p.stderr)
            nr,pr=json.loads(n.stdout),json.loads(p.stdout)
            assert canonical(nr)==canonical(pr),label
            independent(json.loads(raw),nr);oracle+=1;valid+=1
            output=sha(canonical(nr))
        else:
            assert n.returncode!=0 and p.returncode==2 and n.stdout==p.stdout==b'',(label,n.returncode,p.returncode)
            assert n.stderr==b'Local data operation refused\n' and p.stderr.startswith(b'L02 input error: '),(label,n.stderr,p.stderr)
            refused+=1;output=None
        receipt.append(dict(case=label,request_sha256=sha(raw),native_exit=n.returncode,producer_exit=p.returncode,canonical_output_sha256=output,native_stdout_sha256=sha(n.stdout),producer_stdout_sha256=sha(p.stdout),native_stderr_sha256=sha(n.stderr),producer_stderr_sha256=sha(p.stderr)))
        return output
    fixed=[
      ('empty',request([],[])),
      ('typed keys',request([{'id':x,'v':x} for x in [False,0,0.0,-0.0,True,1,1.0,'1','0','']],[{'id':x,'v':None} for x in [False,0,0.0,-0.0,True,1,1.0,'1','0','']])),
      ('presence',request([{'id':'x','v':None}],[{'id':'x','other':None}])),
      ('duplicates unequal',request([{'id':'x','v':1}]*3+[{'id':'x','v':2}],[{'id':'x','v':1},{'id':'x','v':3}])),
      ('duplicate identical',request([{'id':'x'}]*3,[{'id':'x'}]*3)),
      ('one sided duplicates',request([], [{'id':'x'}]*2)),
      ('composite',request([{'id':'a|b','k':'c'},{'id':'a','k':'b|c'}],[{'id':'a|b','k':'c','v':'é'}],['id','k'])),
      ('max rows',request([{'id':i} for i in range(1000)],[{'id':i} for i in range(500,1500)])),
      ('max fields',request([{'id':1,**{str(i):None for i in range(127)}}],[])),
      ('max key length',request([{'é'*64:1}],[],['é'*64])),
      ('max text',request([{'id':1,'v':'é'*2048}],[])),
      ('max integer',request([{'id':2**53-1}], [{'id':-(2**53-1)}])),
      ('max composite',request([dict.fromkeys('abcdefgh',1)],[],list('abcdefgh'))),
    ]
    for label,q in fixed:pair(label,canonical(q))
    for i in range(120):
        keys=['id','k'] if i%3==0 else ['id']
        def rows():
            out=[]
            for _ in range(rng.randrange(20)):
                r={'id':rng.choice([False,0,0.0,-0.0,True,1,1.0,'1','é','𐀀'])}
                if 'k' in keys:r['k']=rng.choice([1,'1',True])
                if rng.random()<.7:r['v']=rng.choice([None,False,0,0.0,-0.0,1,1.0,'1',''])
                if rng.random()<.4:r['extra']=rng.choice([None,'a'])
                out.append(r)
                if rng.random()<.25:out.append(dict(r))
            return out
        q=request(rows(),rows(),keys);digest=pair(f'generated-{i:03}',canonical(q))
        if i<30:
            rng.shuffle(q['before']);rng.shuffle(q['after'])
            assert pair(f'permutation-{i:03}',canonical(q))==digest;permutations+=1
    bad=[b'{}',b'[]',b'{"before":[],"before":[]}',b'\xff',b' '*1048577,
         canonical(request([{'v':1}],[])),canonical(request([{'id':None}],[])),
         canonical(request([{'id':1,'v':[]}],[])),canonical(request([{'id':1,'v':{}}],[])),
         canonical(request([{'id':2**53}],[])),canonical(request([{'id':'\ud800'}],[])),
         canonical(request([{'id':1,'v':'é'*2049}],[])),canonical(request([{'id':1}]*1001,[])),
         canonical(request([{'id':1,**{str(i):0 for i in range(128)}}],[])),
         canonical(request([{'id':1,**{str(i):0 for i in range(127)}}],[{'id':1,'other':0}])),
         canonical(request([],[],[])),canonical(request([],[],['id','id'])),canonical(request([],[],list('abcdefghi'))),
         canonical(request([],[],['é'*65])),b'{"before":[{"id":1e999}],"after":[],"key_fields":["id"]}',
         b'{"before":[{"id":NaN}],"after":[],"key_fields":["id"]}',
         b'{"before":[{"id":1,"id":2}],"after":[],"key_fields":["id"]}',
         b'{"before":[],"after":[],"key_fields":["id"],"extra":1}',
         canonical(request([{'id':1,'v':'x'*4096}]*300,[]))]
    for i,x in enumerate(bad):pair(f'refusal-{i:03}',x,False)
    return dict(schema='pocket.lattice.l02.native_cli_v9_continuity.v1',claim_comment_id=8251636352,main='64cee0bbf864a68bc83098841e2e5c7b6b606d55',producer_pr85='1ca528f7a636bc85df1d125815cff54d83dff506',wrapper_blob='be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6',source_pins_sha256=sha((HERE/'source-pins.json').read_bytes()),valid=valid,refused=refused,independent_oracle=oracle,permutation_pairs=permutations,case_count=len(receipt),cases=receipt)
if __name__=='__main__':sys.stdout.buffer.write(canonical(run())+b'\n')
