"""Fixed actual reviewed Python E10 and new Node CLI replay."""
import hashlib,itertools,json,pathlib,random,subprocess,sys
from fractions import Fraction
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PINS={'portable_lattice/l10/js-bounds/eligibility_bounds.mjs':'4e7a1ef69ce25ba636ac54d7a69b3e420f4f37801448d5e33a2e947fa9164cf9','portable_lattice/l10/wave-bounds/wave_bounds.py':'8f47f87bc8adfb7042d9f8d7c039db3abad969aaaaa95e9990bed3533690d690','portable_lattice/l10/bounds/eligibility_bounds.py':'cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8','portable_lattice/l10/survey_flow.py':'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'}
def enc(q):return json.dumps(q,ensure_ascii=True,separators=(',',':')).encode()
def pair(raw,good=True):
    p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l10/wave-bounds/wave_bounds.py')],cwd=ROOT,input=raw,capture_output=True,timeout=30)
    j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=30)
    if not good:
        assert p.returncode==j.returncode==2 and p.stdout==j.stdout==b'' and json.loads(p.stderr)==json.loads(j.stderr),(p,j)
        return
    assert p.returncode==j.returncode==0 and p.stderr==j.stderr==b'',(p,j)
    expected=json.loads(p.stdout);del expected['request_sha256'];del expected['roster_sha256']
    for w in expected['waves']:
        del w['receipt'];del w['bounds']['schema'];del w['bounds']['survey_flow_report_sha256']
    actual=json.loads(j.stdout);assert expected==actual,(expected,actual)
    return actual
METRICS={'eligible_complete':(False,{'complete'}),'invited_eligible_complete':(True,{'complete'}),'eligible_nonexcluded_recorded_response':(False,{'complete','partial'}),'invited_eligible_nonexcluded_recorded_response':(True,{'complete','partial'})}
def enumerate_rates(rows,inv,status):
    u=[r for r in rows if r['eligibility']=='unknown']
    vals=set();undefined=False
    for bits in itertools.product((False,True),repeat=len(u)):
        chosen={r['id'] for r,b in zip(u,bits) if b}
        den=[r for r in rows if (r['eligibility']=='eligible' or r['id'] in chosen) and (not inv or r['invited'])]
        if not den:undefined=True;continue
        vals.add(Fraction(sum(r['response_status'] in status for r in den),len(den)))
    return vals,undefined
def frac(x):return None if x is None else Fraction(x['numerator'],x['denominator'])
def oracle(q,r):
    checks=0
    for k,diff in enumerate(r['adjacent_differences']):
        for name,(inv,status) in METRICS.items():
            a,au=enumerate_rates(q['waves'][k]['records'],inv,status)
            b,bu=enumerate_rates(q['waves'][k+1]['records'],inv,status)
            vals={y-x for x in a for y in b};m=diff['metrics'][name]
            assert m['defined_pair_available']==bool(vals) and m['undefined_assignment_possible']==(au or bu)
            assert m['before_undefined_assignment_possible']==au and m['after_undefined_assignment_possible']==bu
            if vals:
                lo,hi=min(vals),max(vals);assert frac(m['minimum_delta'])==lo and frac(m['maximum_delta'])==hi
                assert frac(m['minimum_witness']['after']['fraction'])-frac(m['minimum_witness']['before']['fraction'])==lo
                assert frac(m['maximum_witness']['after']['fraction'])-frac(m['maximum_witness']['before']['fraction'])==hi
                assert m['classification']==('guaranteed_greater' if lo>0 else 'guaranteed_less' if hi<0 else 'exact_equal' if lo==hi==0 else 'overlap_or_touch')
            else:assert m['minimum_delta'] is None and m['maximum_delta'] is None and m['classification']=='unavailable'
            checks+=1
    return checks
def row(id,e='unknown',inv=True,s='none'):
    r=dict(id=id,eligibility=e,invited=inv,response_status=s)
    if s=='excluded':r['exclusion_reason']='synthetic'
    return r
def wave(id,records):return dict(wave_id=id,records=records)
def run():
    for p,h in PINS.items():assert hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h
    rng=random.Random(20270101);valid=refused=controls=metric_checks=0
    q=json.loads((HERE/'example.json').read_bytes());pair(enc(q));valid+=1
    names=['a','b','𐀀','\ue000','é','__proto__']
    for i in range(120):
        roster=rng.sample(names,rng.randrange(0,7));waves=[]
        for k in range(rng.randrange(2,5)):
            records=[]
            for rid in rng.sample(roster,rng.randrange(len(roster)+1)):
                inv=rng.choice([True,False]);s=rng.choice(['none','partial','complete','excluded']) if inv else 'none'
                records.append(row(rid,rng.choice(['eligible','ineligible','unknown']),inv,s))
            waves.append(wave('w'+str(k),records))
        q=dict(roster_ids=roster,waves=waves);metric_checks+=oracle(q,pair(enc(q)));valid+=1;controls+=1
    ids=[str(i) for i in range(5000)]
    for q in [dict(roster_ids=[],waves=[wave(str(i),[]) for i in range(32)]),
              dict(roster_ids=ids,waves=[wave(str(i),[]) for i in range(20)]),
              dict(roster_ids=ids,waves=[wave('one',[row(i,'eligible',False) for i in ids]),wave('two',[row(i,'unknown',True,'complete') for i in ids])]),
              dict(roster_ids=['é'*64],waves=[wave('é'*64,[row('é'*64)]),wave('x',[])])]:
        pair(enc(q));valid+=1
    bad=[b'{}',b'{"roster_ids":[],"roster_ids":[]}',b'{"waves":0}',b'{"waves":NaN}',b'\xff',b' '*1048577]
    for q in [dict(roster_ids=['a','a'],waves=[wave('w',[])]),dict(roster_ids=['a'],waves=[]),
        dict(roster_ids=[],waves=[wave('w',[]),wave('w',[])]),dict(roster_ids=[],waves=[wave('w',[row('a')])]),
        dict(roster_ids=['a'],waves=[wave('w',[row('a'),row('a')])]),dict(roster_ids=['a'],waves=[wave('w',[row('a','eligible',False,'complete')])]),
        dict(roster_ids=['é'*65],waves=[wave('w',[])]),dict(roster_ids=['\ud800'],waves=[wave('w',[])]),
        dict(roster_ids=[' '],waves=[wave('w',[])]),dict(roster_ids=[],waves=[wave(str(i),[]) for i in range(33)]),
        dict(roster_ids=ids,waves=[wave(str(i),[]) for i in range(21)]),dict(roster_ids=ids+['extra'],waves=[wave('w',[])]),
        dict(roster_ids=['a'],waves=[wave('w',[dict(row('a','unknown',True,'excluded'),exclusion_reason='BAD')])]),
        dict(roster_ids=['a'],waves=[wave('w',[dict(row('a'),invited=1)])])]:
        bad.append(enc(q))
    for raw in bad:pair(raw,False);refused+=1
    print(json.dumps(dict(valid_pairs=valid,refused_pairs=refused,independent_cartesian_cases=controls,independent_metric_checks=metric_checks,total_pairs=valid+refused),sort_keys=True))
if __name__=='__main__':run()
