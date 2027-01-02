"""Fixed paired native v9 grid CLI qualification, synthetic data only."""
import collections,datetime as dt,hashlib,itertools,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
NATIVE=HERE/'reviewed-native'/'native_data.py'
ORIGINAL=HERE/'reviewed-original'/'grid_coverage.py'
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def verify_pins():
    pin_bytes=(HERE/'source-pins.json').read_bytes()
    assert sha(pin_bytes)=='bc3bf3e47d151acc8f7390365e520c37e9f0b45f3a143367915f59f6f13fc2a5'
    pins=json.loads(pin_bytes)
    assert set(pins)=={p.name for p in (HERE/'reviewed-native').iterdir() if p.is_file()}
    for k,v in pins.items():
        b=(HERE/'reviewed-native'/k).read_bytes()
        assert len(b)==v['bytes'] and sha(b)==v['sha256']
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==v['git_blob']
    assert sha(ORIGINAL.read_bytes())=='eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868'
def ordinal(s):
    d=dt.datetime.fromisoformat(s[:-1])
    return (d.toordinal()-1)*86400+d.hour*3600+d.minute*60+d.second
def stamp(x):
    d,s=divmod(x,86400);h,s=divmod(s,3600);m,s=divmod(s,60)
    return dt.datetime.combine(dt.date.fromordinal(d+1),dt.time(h,m,s)).isoformat(timespec='seconds')+'Z'
def request(start,end,step,obs):return dict(start=start,end=end,step_seconds=step,observations=obs)
def qoffset(base,length,step,offsets):
    b=ordinal(base)
    return request(base,stamp(b+length),step,[stamp(b+x) for x in offsets])
def oracle(q,r):
    start,end=map(ordinal,(q['start'],q['end']));step=q['step_seconds']
    expected=list(range(start,end,step));points=set(expected);obs=collections.Counter(map(ordinal,q['observations']))
    observed=[x for x in expected if x in obs];off={x:n for x,n in obs.items() if start<=x<end and x not in points};out={x:n for x,n in obs.items() if x<start or x>=end}
    missing=set(expected)-set(observed);gaps=[]
    for missing_flag,group in itertools.groupby(expected,key=lambda x:x in missing):
        values=list(group)
        if missing_flag:gaps.append(dict(start=stamp(values[0]),end=stamp(min(end,values[-1]+step)),buckets=len(values)))
    expected_report=dict(schema='pocket.lattice.l03.utc_grid_coverage.v1',observation_only=True,start=q['start'],end=q['end'],step_seconds=step,expected_buckets=len(expected),observed_buckets=len(observed),missing_buckets=len(missing),observed_fraction=dict(numerator=len(observed),denominator=len(expected)) if expected else None,total_observations=sum(obs.values()),duplicate_on_grid_observations=sum(obs[x] for x in observed)-len(observed),off_grid_observations=sum(off.values()),out_of_window_observations=sum(out.values()),observed_points=[dict(timestamp=stamp(x),count=obs[x]) for x in observed],off_grid_points=[dict(timestamp=stamp(x),count=off[x]) for x in sorted(off)],out_of_window_points=[dict(timestamp=stamp(x),count=out[x],side='before_start' if x<start else 'at_or_after_end') for x in sorted(out)],gap_ranges=gaps)
    assert canonical(expected_report)==canonical(r)
    assert r['observed_buckets']+r['duplicate_on_grid_observations']+r['off_grid_observations']+r['out_of_window_observations']==r['total_observations']
    assert sum(x['buckets'] for x in r['gap_ranges'])==r['missing_buckets']
def run():
    verify_pins();cases=[];counts=collections.Counter();rng=random.Random(20270103)
    def compare(label,raw,valid=True):
        n=subprocess.run([sys.executable,'-I','-B',str(NATIVE),'call','data.utc_grid_coverage'],input=raw,capture_output=True,timeout=20,cwd=HERE)
        p=subprocess.run([sys.executable,'-I','-B',str(ORIGINAL)],input=raw,capture_output=True,timeout=20,cwd=HERE)
        digest=None
        if valid:
            assert n.returncode==p.returncode==0 and n.stderr==p.stderr==b'',(label,n.stderr,p.stderr)
            nr,pr=json.loads(n.stdout),json.loads(p.stdout)
            assert canonical(nr)==canonical(pr),label;oracle(json.loads(raw),nr);digest=sha(canonical(nr));counts['valid']+=1;counts['oracle']+=1
        else:
            assert n.returncode!=0 and p.returncode==2 and n.stdout==p.stdout==b'',(label,n,p)
            assert n.stderr==b'Local data operation refused\n' and p.stderr.startswith(b'L03 input error: '),(label,n,p);counts['refused']+=1
        cases.append(dict(case=label,request_sha256=sha(raw),native_exit=n.returncode,producer_exit=p.returncode,canonical_output_sha256=digest,native_stdout_sha256=sha(n.stdout),producer_stdout_sha256=sha(p.stdout),native_stderr_sha256=sha(n.stderr),producer_stderr_sha256=sha(p.stderr)))
        return digest
    b='2000-02-28T23:59:58Z'
    fixed=[
      ('empty',qoffset(b,0,1,[-1,0,0,1])),
      ('leap crossing',qoffset(b,9,2,[-1,0,1,2,2,4,8,9,9,11])),
      ('nonleap 1900',qoffset('1900-02-28T23:59:58Z',7,3,[0,2,3,6,7])),
      ('earliest supported',qoffset('0001-01-01T00:00:00Z',5,2,[0,1,2,5])),
      ('latest supported',qoffset('9999-12-31T23:59:49Z',10,3,[-1,0,2,3,6,9,10])),
      ('duration smaller step',qoffset(b,1,366*86400,[0,1])),
      ('max step crossing years',request('1999-01-01T00:00:00Z','2002-01-01T00:00:00Z',366*86400,['1999-01-01T00:00:00Z','2000-01-01T00:00:00Z','2002-01-01T00:00:00Z'])),
      ('max expected',qoffset(b,10000,1,[0,9999,10000])),
      ('max observations',qoffset(b,5,2,[0,1,5,-1]*5000)),
      ('alternating gaps',qoffset(b,10000,1,list(range(0,10000,2)))),
      ('all expected observed',qoffset(b,10000,1,list(range(10000)))),
      ('no observations',qoffset(b,7,3,[])),
      ('all off and outside',qoffset(b,7,3,[-1,-1,1,4,8,8])),
    ]
    for label,q in fixed:compare(label,canonical(q))
    raw=canonical(qoffset(b,9,2,[0,2,9]));compare('exact raw byte cap',raw+b' '*(1048576-len(raw)))
    for i in range(120):
        base=rng.choice(['1600-02-28T23:59:58Z','1900-02-28T23:59:57Z','2024-02-29T23:59:55Z','1970-01-01T00:00:00Z','9999-12-30T23:59:55Z','0001-01-02T00:00:00Z'])
        length=rng.randrange(0,100);step=rng.randrange(1,25);offsets=[rng.randrange(-5,length+6) for _ in range(rng.randrange(0,45))]
        q=qoffset(base,length,step,offsets);d=compare(f'generated-{i:03}',canonical(q))
        if i<30:rng.shuffle(q['observations']);assert compare(f'permutation-{i:03}',canonical(q))==d;counts['permutations']+=1
    base=qoffset(b,10,1,[]);invalid=[b'{}',b'[]',b'{"start":"a","start":"b"}',b'\xff',b' '*1048577]
    for val in [0,-1,366*86400+1,True,1.0,2**53]:
        invalid.append(canonical(dict(base,step_seconds=val)))
    for ts in ['0000-01-01T00:00:00Z','1900-02-29T00:00:00Z','2024-02-30T00:00:00Z','2024-01-01T24:00:00Z','2024-01-01T00:00:60Z','2024-01-01T00:00:00+00:00','2024-01-01T00:00:00.0Z','2024-01-01t00:00:00z','\ud800',None,1]:
        invalid.append(canonical(dict(base,observations=[ts])))
    invalid.extend([canonical(dict(base,end='0001-01-01T00:00:00Z')),canonical(qoffset(b,10001,1,[])),canonical(qoffset(b,1,1,[0]*20001)),canonical(dict(base,observations={})),canonical(dict(base,extra=1)),canonical(base)+b'x',canonical(base).replace(b'"step_seconds":1',b'"step_seconds":1e0'),canonical(base).replace(b'"step_seconds":1',b'"step_seconds":NaN')])
    for i,raw in enumerate(invalid):compare(f'refusal-{i:03}',raw,False)
    return dict(schema='pocket.lattice.l03.native_cli_v9_qualification.v1',claim_comment_id=8251638132,main='64cee0bbf864a68bc83098841e2e5c7b6b606d55',producer_pr109='f1d2ecd402756de938c3914cee85b8e93fc385f4',wrapper_blob='be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6',source_pins_sha256=sha((HERE/'source-pins.json').read_bytes()),counts=dict(counts),case_count=len(cases),cases=cases)
if __name__=='__main__':sys.stdout.buffer.write(canonical(run())+b'\n')
