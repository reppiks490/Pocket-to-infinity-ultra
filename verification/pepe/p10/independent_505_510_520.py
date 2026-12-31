"""Independent literal-only comparison checks on abstract labels and original silent metadata."""
from itertools import permutations,product,combinations
from decimal import Decimal
from fractions import Fraction
import csv,io
from contributor_order_compare import compare
from silent_cue_lanes import pack
from interval_depth_ledger import total
def fail(f,a):
    try:f(a)
    except ValueError:return
    raise AssertionError("invalid argument accepted")
def contributor_order():
    allseq=[list(s) for n in range(4) for s in permutations("ABC",n)]
    count=0
    for l,r in product(allseq,repeat=2):
        shared=set(l)&set(r)
        for ls,rs in product(("complete","partial"),repeat=2):
            a={"left":{"work":"W","source":"L","scope":ls,"contributors":l},"right":{"work":"W","source":"R","scope":rs,"contributors":r}}
            result=compare(a)
            invert=sum((l.index(x)<l.index(y))!=(r.index(x)<r.index(y)) for x,y in combinations(sorted(shared),2))
            mismatch=invert>0 or (ls=="complete" and not set(r)<=set(l)) or (rs=="complete" and not set(l)<=set(r))
            expected="literal_disagreement" if mismatch else "complete_order_agreement" if ls==rs=="complete" else "compatible_partial_claims"
            assert result["status"]==expected and result["inversions"]==invert
            assert result["shared"]==[x for x in l if x in shared]
            count+=1
    fail(compare,{"left":{"work":"W","source":"L","scope":"complete","contributors":["A","A"]},"right":{"work":"W","source":"R","scope":"partial","contributors":[]}})
    return count,1
def silent():
    count=0
    intervals=[(a,b) for a in range(5) for b in range(a+1,6)]
    for n in (0,1,2,3):
        for picked in combinations(intervals,n):
            rows=[{"id":"C"+str(i),"start":a,"end":b,"text":"Original silent frame 🐸"} for i,(a,b) in enumerate(picked)]
            r=pack({"duration_frames":5,"cues":rows[::-1]})
            events=sorted([(a,1) for a,b in picked]+[(b,-1) for a,b in picked])
            peak=active=0
            for _,d in events:
                active+=d;peak=max(peak,active)
            assert r["lane_count"]==peak
            for a,b in combinations(r["assignments"],2):
                if a["lane"]==b["lane"]:assert max(a["start"],b["start"])>=min(a["end"],b["end"])
            assert len(list(csv.DictReader(io.StringIO(r["timing_csv"]))))==len(rows)
            count+=1
    fail(pack,{"duration_frames":5,"cues":[{"id":"A","start":4,"end":6,"text":""}]})
    return count,1
def depth():
    count=0
    kinds=[("gap",None,None),("null","mm",None),("zero","in","0"),("known","in","0.125"),("known","mm","2.500001")]
    for states in product(kinds,repeat=4):
        rows=[];observed=missing=gap=zero=0;amount=Decimal(0)
        for i,(state,unit,v) in enumerate(states):
            start=i*7;end=start+7
            if state=="gap":gap+=7;continue
            rows.append({"id":"I"+str(i),"series":"Synthetic","start":start,"end":end,"unit":unit,"depth":v})
            if state=="null":missing+=7;continue
            observed+=7;zero+=state=="zero";amount+=Decimal(v)*(Decimal("25.4") if unit=="in" else 1)
        result=total({"start_second":0,"end_second":28,"series":"Synthetic","intervals":rows[::-1]})
        assert (result["observed_seconds"],result["null_seconds"],result["gap_seconds"],result["zero_intervals"])==(observed,missing,gap,zero)
        assert (None if result["known_depth_mm"] is None else Fraction(result["known_depth_mm"]))==(Fraction(amount) if observed else None)
        assert result["complete"]==(observed==28)
        count+=1
    fail(total,{"start_second":0,"end_second":5,"series":"Synthetic","intervals":[{"id":"I","series":"Synthetic","start":0,"end":3,"unit":"mm","depth":"2"},{"id":"J","series":"Synthetic","start":2,"end":5,"unit":"mm","depth":"0"}]})
    return count,1
if __name__=="__main__":
    for name,f in [("abstract_order",contributor_order),("silent_lanes",silent),("synthetic_depth",depth)]:
        print(name,*f())
