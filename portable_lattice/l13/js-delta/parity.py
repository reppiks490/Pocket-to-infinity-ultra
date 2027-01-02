import json,pathlib,random,subprocess,sys,math
from fractions import Fraction
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
EXCLUDED=('validated_before_renderer_sha256','validated_after_renderer_sha256','html','text','html_sha256','text_sha256','request_sha256')
def pair(raw,good=True):
    p=subprocess.run([sys.executable,'-B','-m','portable_lattice.l13.delta.dictionary_delta'],cwd=ROOT,input=raw,capture_output=True,timeout=20)
    j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=20)
    if not good:
        assert p.returncode==j.returncode==2 and p.stdout==j.stdout==b'',(p,j)
        assert json.loads(p.stderr)==json.loads(j.stderr)
        return
    assert p.returncode==j.returncode==0 and p.stderr==j.stderr==b'',(p,j)
    expected=json.loads(p.stdout)
    for k in EXCLUDED:del expected[k]
    actual=json.loads(j.stdout);assert expected==actual,(expected,actual)
    return actual
def enc(q):return json.dumps(q,ensure_ascii=True,separators=(',',':')).encode()
def make(names,n,rng):
    fields=[];counts=[]
    for name in names:
        f=dict(name=name,type=rng.choice(['str','integer','数字']),description=rng.choice(['measure','<script>& inert','é','𐀀']),required=rng.choice([True,False]))
        if rng.random()<.5:f['unit']=rng.choice(['','m','μ'])
        a=rng.randint(0,n);z=rng.randint(0,n-a)
        c=dict(column=name,denominator=n,absent=a,null=z,observed=n-a-z)
        if rng.random()<.5:c['unobserved']=a+z
        fields.append(f);counts.append(c)
    rng.shuffle(fields);rng.shuffle(counts)
    return dict(fields=fields,column_counts=counts)
def oracle(q,r):
    left={c['column']:c for c in q['before']['column_counts']};right={c['column']:c for c in q['after']['column_counts']}
    assert r['counts']==dict(common=len(left.keys()&right.keys()),introduced=len(right.keys()-left.keys()),removed=len(left.keys()-right.keys()))
    for f in r['fields']:
        for label,k in [('absent','absent'),('null','null'),('nonnull','observed')]:
            values=[];obs=f['observed_metrics'][label]
            for src,side in [(left,'before'),(right,'after')]:
                row=src.get(f['field'])
                v=None if row is None or row['denominator']==0 else Fraction(row[k],row['denominator'])
                expected=None if v is None else dict(numerator=v.numerator,denominator=v.denominator)
                assert obs[side]['fraction']==expected
                values.append(v)
            b,a=values;d='unavailable' if b is None or a is None else 'increased' if a>b else 'decreased' if a<b else 'unchanged'
            assert obs['direction']==d
def run():
    rng=random.Random(20261231);valid=refused=controls=0
    q=json.loads((HERE/'example.json').read_bytes());pair(enc(q));valid+=1
    names=['x','y','é','𐀀','\ue000','a & <','__proto__']
    for i in range(120):
        q={k:make(rng.sample(names,rng.randint(1,len(names))),rng.choice([0,1,2,5,999999999,1000000000]),rng) for k in ('before','after')}
        oracle(q,pair(enc(q)));valid+=1;controls+=1
    for q in [dict(before=make([str(i) for i in range(128)],0,rng),after=make([str(i) for i in range(128)],1,rng)),
              dict(before=make(['é'*64],1,rng),after=make(['é'*64],0,rng)),
              dict(before=make(['x'],1000000000,rng),after=make(['x'],999999999,rng))]:
        if q['before']['column_counts'][0]['denominator']==1000000000:
            for side in q.values():
                c=side['column_counts'][0];c.update(absent=c['denominator']-1,null=0,observed=1);c.pop('unobserved',None)
        oracle(q,pair(enc(q)));valid+=1;controls+=1
    base=dict(before=make(['x'],1,rng),after=make(['x'],1,rng))
    raw=enc(base)
    invalid=[b'{}',b'{"before":{},"before":{}}',b'{"a":NaN}',b'\xff',b' '*524289]
    for token in [b'1.0',b'1e0',b'true',b'1000000001',b'-1']:
        invalid.append(raw.replace(b'"denominator":1',b'"denominator":'+token,1))
    import copy
    for bad in ['duplicate','unmatched','margins','unobserved','control','empty','long','extra','required','rows']:
        q=copy.deepcopy(base);s=q['before'];f=s['fields'][0];c=s['column_counts'][0]
        if bad=='duplicate':s['fields']*=2;s['column_counts']*=2
        if bad=='unmatched':c['column']='z'
        if bad=='margins':c['absent']=2
        if bad=='unobserved':c['unobserved']=2
        if bad=='control':f['description']='x\u200d'
        if bad=='empty':f['description']=' '
        if bad=='long':f['name']='é'*65;c['column']=f['name']
        if bad=='extra':f['unknown']=1
        if bad=='required':f['required']=1
        if bad=='rows':s.update(make([str(i) for i in range(129)],1,rng))
        invalid.append(enc(q))
    for x in invalid:pair(x,False);refused+=1
    print(json.dumps(dict(valid_pairs=valid,refused_pairs=refused,independent_rational_controls=controls,total_pairs=valid+refused),sort_keys=True))
if __name__=='__main__':run()
