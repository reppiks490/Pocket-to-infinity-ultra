"""Exact pinned native v8 fixed-route independent qualification."""
import ast,hashlib,json,os,random,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SRC=HERE/'native_data'
PINS=json.loads((HERE/'SOURCE_PINS.json').read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def verify_pins():
    assert {p.name for p in SRC.iterdir()}==set(PINS)
    safe={'argparse','hashlib','json','pathlib','sys','re','fractions','math','collections','datetime','xml','decimal','html','csv','io','calendar'}
    inventory={}
    for n,pin in PINS.items():
        p=SRC/n;assert p.is_file() and not p.is_symlink();b=p.read_bytes()
        assert sha(b)==pin['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()==pin['git_blob'] and len(b)==pin['bytes']
        a=ast.parse(b);imports=[]
        for node in ast.walk(a):
            if isinstance(node,ast.Import):imports.extend(x.name.split('.')[0] for x in node.names)
            elif isinstance(node,ast.ImportFrom):assert node.level==0;imports.append(node.module.split('.')[0])
            elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name):assert node.func.id not in {'eval','exec','compile','__import__','open'}
        assert set(imports)<=safe|({p.removesuffix('.py') for p in PINS if p!='native_data.py'} if n=='native_data.py' else set())
        inventory[n]={'imports':sorted(set(imports)),'top_level_statement_types':[type(node).__name__ for node in a.body]}
    w=ast.parse((SRC/'native_data.py').read_bytes())
    pins=next(ast.literal_eval(x.value) for x in w.body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='PINS')
    assert pins=={n:p['sha256'] for n,p in PINS.items() if n!='native_data.py'}
    assert PINS['native_data.py']['git_blob']=='cce25a34dc29b97a8abab03416de867aa5f4c27e'
    assert PINS['reconcile.py']['sha256']=='d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8' and PINS['reconcile.py']['git_blob']=='993fb32a81eb24ce5671811774df0b292cf19227'
    return inventory
def run(raw):
    env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TMP','TEMP') if k in os.environ}
    args=[sys.executable,'-I','-B']
    return [subprocess.run(args+list(a),input=raw,capture_output=True,cwd=SRC,timeout=15,env=env) for a in [(str(SRC/'reconcile.py'),),(str(SRC/'native_data.py'),'call','science.measurement_claim_reconcile')]]
from fractions import Fraction
from collections import Counter
from itertools import combinations
FIELDS=('measurement_id','window_start','window_end','unit')
ID=('measurement_id','source_id','revision_id')
def exact(v):
    sign=-1 if v.startswith('-') else 1
    raw=v.lstrip('+-');a,_,b=raw.partition('.')
    return Fraction(sign*int(a+b),10**len(b))
def show(v):
    if not v:return '0'
    n=0
    while (v*10**n).denominator!=1:n+=1
    k=int(v*10**n);s=str(abs(k)).zfill(n+1);return ('-' if k<0 else '')+(s[:-n]+'.'+s[-n:] if n else s)
def context(g):return dict(zip(FIELDS,g))
def ident(i):return dict(zip(ID,i))
def oracle(req):
    rows=req['claims'];tol=exact(req['tolerance']);groups={};identities={}
    for r in rows:
        g=tuple(r[k] for k in FIELDS);i=tuple(r[k] for k in ID);v=exact(r['value'])
        groups.setdefault(g,set()).add((i,v));identities.setdefault(i,Counter())[(g,v)]+=1
    repeats=[];conflicts=[];bad=set()
    for i,observations in sorted(identities.items()):
        variants=[dict(context(g),value=show(v),count=n) for (g,v),n in sorted(observations.items())]
        repeats.extend(dict(ident(i),**x) for x in variants if x['count']>1)
        if len(variants)>1:bad.add(i);conflicts.append(dict(ident(i),variants=variants))
    result=[]
    for g,claims in sorted(groups.items()):
        sources=sorted(set(i[1] for i,v in claims));lo=min(v for i,v in claims);hi=max(v for i,v in claims)
        cross=[abs(v-w) for ((i,v),(j,w)) in combinations(claims,2) if i[1]!=j[1]];maximum=max(cross) if cross else None
        source_rows=[{'source_id':s,'claims':[{'revision_id':i[2],'value':show(v)} for i,v in sorted(claims) if i[1]==s]} for s in sources]
        result.append(dict(context(g),comparable=bool(cross),source_count=len(sources),unique_claims=len(claims),minimum=show(lo),maximum=show(hi),spread=show(hi-lo),
            cross_source_spread=show(maximum) if maximum is not None else None,tolerance_disagreement=maximum>tol if maximum is not None else None,
            ambiguous_sources=[s['source_id'] for s in source_rows if len(s['claims'])>1],revision_conflict=any(i in bad for i,v in claims),sources=source_rows))
    return {'tolerance':show(tol),'counts':{'input_claims':len(rows),'unique_claims':sum(map(len,groups.values())),'comparable_groups':sum(g['comparable'] for g in result),'groups':len(result)},'groups':result,'repeated_revisions':repeats,'conflicting_revisions':conflicts}
def claim(value,source='a',rev='r',unit='kg',measurement='m',start='2026-01-01T00:00:00Z',end='2026-01-01T00:01:00Z'):
    return dict(measurement_id=measurement,window_start=start,window_end=end,unit=unit,source_id=source,revision_id=rev,value=value)
def spec(claims,tol='0'):return dict(claims=claims,tolerance=tol)
def compare(q,raw=None):
    raw=canon(q) if raw is None else raw
    a,b=run(raw);assert a.returncode==b.returncode==0 and not a.stderr and not b.stderr,(a.stderr,b.stderr)
    x,y=json.loads(a.stdout),json.loads(b.stdout)
    assert x==y==oracle(q),(x,oracle(q))
    return {'request_sha256':sha(raw),'canonical_result_sha256':sha(canon(x)),'direct_stdout_sha256':sha(a.stdout),'native_stdout_sha256':sha(b.stdout)}
def main():
    static=verify_pins();out={}
    q=spec([claim('+001.200'),claim('1.2'),claim('9',rev='r2'),claim('-4',source='b'),claim('1.2',unit='g'),claim('2',end='2026-01-01T00:02:00Z'),claim('2',measurement='n')],'13')
    out['compound']=compare(q)
    rng=random.Random(833);values=['+001.200','1.2','-0.0','0','-1.001','1.001','-99999999999999999999999999999999.99999999999999999999999999999999','0.00000000000000000000000000000001']
    for j in range(100):
        claims=[claim(rng.choice(values),source=rng.choice(['a','b','c']),rev=rng.choice(['r','r2']),unit=rng.choice(['kg','g']),measurement=rng.choice(['m','n']),end=rng.choice(['2026-01-01T00:01:00Z','2026-01-01T00:02:00Z'])) for _ in range(rng.randrange(12))]
        if claims and rng.randrange(2):claims.append(claims[0].copy())
        out[f'seed-{j:03}']=compare(spec(claims,rng.choice(['0','2','99999999999999999999999999999999.99999999999999999999999999999999'])))
    for j,q in enumerate([spec([]),spec([claim('0')]*2000),spec([claim('1',source='a',rev='😀'*32),claim('1.00000000000000000000000000000001',source='b')],'0.00000000000000000000000000000001'),spec([claim('-99999999999999999999999999999999.99999999999999999999999999999999'),claim('99999999999999999999999999999999.99999999999999999999999999999999',source='b')])]):
        out[f'boundary-{j}']=compare(q)
    raw=canon(spec([]));padded=raw+b' '*(1048576-len(raw));out['native-cap-exact']=compare(spec([]),padded)
    a,b=run(padded+b' ');assert a.returncode==0 and b.returncode!=0 and not b.stdout
    invalid=[spec([claim('1e2')]),spec([claim(1)]),spec([claim('NaN')]),spec([claim('1'*33)]),spec([claim('0',source='😀'*33)]),spec([claim('0',start='2026-02-30T00:00:00Z')]),spec([claim('0',end='2026-01-01T00:00:00Z')]),spec([claim('0',unit=' ')]),spec([claim('0')]*2001),spec([], '-0.01'),dict(spec([]),extra=True),spec([dict(claim('0'),extra='x')])]
    refusals=[]
    for raw in [canon(x) for x in invalid]+[b'\xff',b'{"claims":[],"claims":[],"tolerance":"0"}',b'{"claims":[],"tolerance":NaN}']:
        a,b=run(raw);assert a.returncode!=0 and b.returncode!=0 and 'error' in json.loads(a.stdout) and not b.stdout;refusals.append(sha(raw))
    assert verify_pins()==static
    return {'schema':'l18-d.native-v8.continuity.v1','main':'db0b6da960390bb640a1d09b0a73bb60f70e61ae','root_producer_ref':'7a595225e957bc5bfa37c1b76e45437253e8214a','route':'science.measurement_claim_reconcile','source_pins':PINS,'static_import_review':static,'valid_paired':len(out),'cases':out,'paired_refused':len(refusals),'refusal_request_sha256':refusals,'native_1mib_boundary':{'at_cap_passed':True,'above_cap_native_refused_direct_passed':True},'scope':'synthetic point measurements only; canonical shared result exact, raw stdout order differs; no MCP/live/provider/truth ranking or deployment claim'}
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
