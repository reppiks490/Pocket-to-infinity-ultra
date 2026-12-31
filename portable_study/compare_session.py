"""Replay Pocket on five tasks and compare with one recorded no-tools response."""
import json
from math import comb, isclose, sqrt
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paired import analyze
from roadmap import schedule
from study_evidence import audit
from study_model import assess


# One independent session received the five requests with no tools or prior work.
# Values below are its completed response, including rounded answers.
UNAIDED = [
    dict(mean_delta=-20.41666667, ci95=[-27.25690207,-13.57643126],
         sign_p=0.00634765625, exceptions=["fuzzy"]),
    [3,20], "mismatch",
    {"A":"2026-05-05","B":"2026-05-06","C":"2026-05-07","D":"2026-05-08"},
    0.00000843033194541931,
]
CHANGES = [1,1,1,0,-3,0,1,1,1,1,1,1,1,-1,1,1,1,1,1,1,1,1,1,1,0,1,1,-1,1,0,1,1,1,1]
REQUESTS = [
    "Join example.json runs by ID. Return mean change, paired 95% t interval, exact two-sided sign p excluding ties, and query IDs slower by more than 5 ms. Give five or more decimal places.",
    "Locate 'Books cost $13' in '🌄  Books  cost\n  $13 each.' after collapsing whitespace. Give original code point offsets, zero based, exclusive end.",
    "Compare '80% finished' with '30 of 50 finished.' Return consistent or mismatch.",
    "Schedule A=2 days Jo, B=1 day Jo, C=2 days Ray after A, D=1 day Lee after B and C. Start 2026-05-01. Weekdays, no May 4, one task per owner, longest remaining chain first then ID. Return inclusive finishes.",
    "Return two-sided exact binomial sign p ignoring ties for changes in the receipt, at least nine decimal places."
]


def oracle():
    # Independently aligned by name, with published t(.975,11) rounded to 11 decimals.
    delta = [-21,-25,-18,-28,-23,-21,-18,-26,12,-23,-28,-26]
    mean = sum(delta)/12
    radius = 2.20098516008*sqrt(sum((x-mean)**2 for x in delta)/132)
    return [dict(mean_delta=mean,ci95=[mean-radius,mean+radius],sign_p=26/4096,exceptions=['fuzzy']),
            [3,20], 'mismatch',
            {'A':'2026-05-05','B':'2026-05-06','C':'2026-05-07','D':'2026-05-08'},
            2*sum(comb(30,i) for i in range(4))/2**30]


def pocket(spec):
    report = assess(spec)
    stats = report['stats']
    page = '🌄  Books  cost\n  $13 each.'
    anchor, proportion = audit([dict(id='S', title='Memo', pages=[
        dict(page=1,text=page),dict(page=2,text='30 of 50 finished.')])], [
        dict(id='a',source_id='S',quote='Books cost $13',claim='Cost per book'),
        dict(id='b',source_id='S',quote='30 of 50 finished.',claim='80% finished',check_rate=True)])
    plan = schedule(dict(start='2026-05-01',holidays=['2026-05-04'],tasks=[
        dict(id=k,title=k,owner=owner,days=duration,depends=list(deps))
        for k,owner,duration,deps in [('A','Jo',2,''),('B','Jo',1,''),('C','Ray',2,'A'),('D','Lee',1,'BC')]]))
    return [dict(mean_delta=stats['mean_delta'],ci95=stats['ci95'],sign_p=stats['sign_p'],
                 exceptions=report['decision']['exceptions']), [anchor['start'],anchor['end']],
            proportion['rate_status'], {t['id']:t['finish'] for t in plan['tasks']},
            analyze([dict(id=str(i),before=0,after=v) for i,v in enumerate(CHANGES)])['sign_p']]


def score(got,want):
    first = got[0]
    checks = [first.keys()==want[0].keys() and first['exceptions']==want[0]['exceptions'] and
              all(isclose(x,y,abs_tol=5e-6,rel_tol=0) for x,y in zip(
                  [first['mean_delta'],first['sign_p'],*first['ci95']],
                  [want[0]['mean_delta'],want[0]['sign_p'],*want[0]['ci95']],strict=True)),
              got[1]==want[1],got[2]==want[2],got[3]==want[3],
              isclose(got[4],want[4],abs_tol=5e-10,rel_tol=0)]
    return dict(correct=sum(checks), failed=5-sum(checks), per_task=checks)


def main():
    spec=json.loads((HERE/'example.json').read_bytes())
    expected,actual=oracle(),pocket(spec)
    samples=[]
    for _ in range(31):
        start=perf_counter_ns()
        pocket(spec)
        samples.append(perf_counter_ns()-start)
    print(json.dumps(dict(requests=REQUESTS,inputs=dict(runs=spec['runs'],changes=CHANGES),
                          expected=expected,unaided_response=UNAIDED,pocket_results=actual,
                          unaided=score(UNAIDED,expected),pocket=score(actual,expected),
                          unaided_elapsed_ms=None,unaided_cost=None,
                          pocket_median_local_batch_ms=median(samples)/1e6,pocket_provider_calls=0,
                          pocket_provider_cost_usd=0),indent=2,ensure_ascii=False,allow_nan=False))
    return int(score(actual,expected)['failed']>0)


if __name__=='__main__':
    sys.exit(main())
