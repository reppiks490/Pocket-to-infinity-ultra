"""Fixed synthetic witness comparison; no arbitrary source path or dispatch."""
from pathlib import Path
from fractions import Fraction
from itertools import combinations
import hashlib, json, os, subprocess, sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())['runtime']
L18='portable_lattice/l18/frontier/frontier.py'
L06='portable_lattice/l06/observed-frontier/observed_frontier.py'
EXPECTED_RUNTIME={L18,L06,'portable_lattice/l18/reconcile.py',
                  'portable_lattice/l18/intervals/bounds_audit.py','portable_lattice/l06/missingness.py'}
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def validate():
    assert len(PINS)==5 and set(x['path'] for x in PINS)==EXPECTED_RUNTIME
    for x in PINS:
        p=ROOT/x['path']
        assert p.is_file() and not p.is_symlink()
        b=p.read_bytes()
        assert len(b)==x['bytes'] and sha(b)==x['sha256']
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob']
def main():
    validate()
    fixture=json.loads((HERE/'synthetic.json').read_text())
    prereg=json.loads((HERE/'PREREGISTRATION.json').read_text())
    pre=prereg['expected']
    intervals={r['source_id']:(Fraction(r['lower']),Fraction(r['upper'])) for r in fixture['claims']}
    names=sorted(intervals)
    assert names==['a','b','c','d']
    receipts=[]
    def call(path,q,label,expected=0):
        assert path in (L18,L06)
        raw=canon(q)
        p=subprocess.run([sys.executable,'-I','-B',str(ROOT/path)],input=raw,capture_output=True,
                         cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
        assert p.returncode==expected, (label,p.returncode,p.stderr)
        receipts.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),
                         'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),
                         'stdout_bytes':len(p.stdout),'exit':p.returncode})
        if expected:
            assert not p.stdout
            return None
        assert not p.stderr
        return json.loads(p.stdout)
    producer=call(L18,fixture,'closed interval producer')
    assert producer['schema']=='pocket.lattice.l18.compatibility_frontier.v1'
    assert producer['source_count']==pre['source_count']
    assert not producer['source_truth_verified'] and not producer['actual_source_removal_performed']
    # Exhaustive independent exact subset oracle: intersection of all intervals.
    feasible=[()]
    for k in range(1,len(names)+1):
        for members in combinations(names,k):
            if max(intervals[s][0] for s in members)<=min(intervals[s][1] for s in members):
                feasible.append(members)
    largest=max(map(len,feasible))
    tied=[s for s in feasible if len(s)==largest]
    assert largest==producer['maximum_compatible_sources']==pre['closed_maximum']
    assert [list(s) for s in tied]==pre['tied_sets']
    assert [r['source_ids'] for r in producer['maximum_regions']]==pre['tied_sets']
    assert [[r['lower'],r['upper']] for r in producer['maximum_regions']]==pre['closed_regions']
    # Witness table A comes from actual producer regions. Table B comes from
    # all literal endpoints and internal midpoints independently of producer.
    region_rows=[{s:True for s in r['source_ids']} for r in producer['maximum_regions']]
    points=sorted(set(x for z in intervals.values() for x in z))
    points=sorted(points+[(a+b)/2 for a,b in zip(points,points[1:])])
    grid_rows=[{s:True for s,(lo,hi) in intervals.items() if lo<=p<=hi} for p in points]
    def query(rows):
        return {'required_columns':[],'candidates':[{'column':s,'cost':0} for s in names],
                'strata':[{'stratum_id':'synthetic-witnesses','minimum_complete':1,'rows':rows}]}
    regions=call(L06,query(region_rows),'consumer: actual maximal-region rows')
    grid=call(L06,query(grid_rows),'consumer: independent full witness grid')
    def summary(x):
        groups=x['frontier_by_optional_count']
        m=max(g['optional_count'] for g in groups if g['feasible_subset_count'])
        top=groups[m]
        return {'largest':m,'feasible':x['feasible_subset_count'],
                'feasible_by_size':[g['feasible_subset_count'] for g in groups],
                'largest_sets':[g['optional_columns'] for g in top['subsets']]}
    rs,gs=summary(regions),summary(grid)
    profile=[sum(len(s)==k for s in feasible) for k in range(5)]
    assert rs==gs=={'largest':largest,'feasible':len(feasible),'feasible_by_size':profile,'largest_sets':pre['tied_sets']}
    assert len(feasible)==pre['full_grid_feasible_subsets']==pre['maximal_region_projection_feasible_subsets']
    # Deliberately wrong encoding: false is observed, not absent.
    bad_rows=[{s:s in r for s in names} for r in region_rows]
    bad=summary(call(L06,query(bad_rows),'semantic contrast: false encoded as observed'))
    assert bad['largest']==pre['bad_boolean_encoding_maximum'] and bad['feasible']==16
    assert bad['largest_sets']==[names]
    # Upstream mismatch refuses before downstream handoff.
    wrong=json.loads(json.dumps(fixture));wrong['claims'][0]['unit']='incompatible-u'
    call(L18,wrong,'incompatible-unit refusal',pre['incompatible_unit_exit'])
    # Additional independent boundary: an isolated supplied source has a
    # feasible singleton but never occurs in a maximum-cardinality region.
    second=prereg['second_case_preregistered_before_second_execution']['expected']
    expanded=json.loads(json.dumps(fixture))
    e=dict(expanded['claims'][0],source_id='e',revision_id='r-e',lower='4',upper='4')
    expanded['claims'].append(e)
    expanded_prod=call(L18,expanded,'producer: isolated singleton')
    assert expanded_prod['maximum_compatible_sources']==second['maximum']
    assert [r['source_ids'] for r in expanded_prod['maximum_regions']]==second['tied_sets']
    names=sorted(names+['e'])
    intervals['e']=(Fraction(4),Fraction(4))
    expanded_region_rows=[{s:True for s in r['source_ids']} for r in expanded_prod['maximum_regions']]
    points2=sorted(set(x for z in intervals.values() for x in z))
    points2=sorted(points2+[(a+b)/2 for a,b in zip(points2,points2[1:])])
    expanded_grid_rows=[{s:True for s,(lo,hi) in intervals.items() if lo<=p<=hi} for p in points2]
    ep=summary(call(L06,query(expanded_region_rows),'consumer: isolated-source region projection'))
    eg=summary(call(L06,query(expanded_grid_rows),'consumer: isolated-source full grid'))
    combos=[s for k in range(len(names)+1) for s in combinations(names,k)]
    oracle_full=[s for s in combos if not s or max(intervals[i][0] for i in s)<=min(intervals[i][1] for i in s)]
    oracle_regions=[s for s in combos if any(set(s)<=set(r) for r in expanded_region_rows)]
    missing=sorted(set(oracle_full)-set(oracle_regions))
    assert [list(s) for s in missing]==[second['lost_feasible_subset']]
    assert ep['feasible']==len(oracle_regions)==second['region_projection_feasible']
    assert eg['feasible']==len(oracle_full)==second['full_grid_feasible']
    assert ep['feasible_by_size']==second['region_profile'] and eg['feasible_by_size']==second['full_grid_profile']
    assert ep['largest']==eg['largest']==second['maximum'] and ep['largest_sets']==eg['largest_sets']==second['tied_sets']
    validate()
    out={'scope':'Two fixed synthetic fixtures (four sources and five sources); no inference, real observations, imputation, source removal or actual column selection.',
         'source_files':len(PINS),'producer_regions':producer['maximum_regions'],
         'independent_oracle':{'subset_count':16,'feasible_profile':profile,'witness_points':[str(p) for p in points],
                               'max_regions':pre['closed_regions']},
         'actual_region_projection':rs,'independent_grid_projection':gs,'wrong_false_encoding':bad,
         'isolated_source_boundary':{'actual_region_projection':ep,'full_grid_projection':eg,'lost_feasible_subsets':[list(s) for s in missing],'oracle_subsets':len(combos),'maximum_preserved_not_lossless':True},
         'receipts':receipts,'upstream_refusal_no_downstream':True,'runtime_rehashed':True}
    print(canon(out).decode('ascii'))
if __name__=='__main__':main()
