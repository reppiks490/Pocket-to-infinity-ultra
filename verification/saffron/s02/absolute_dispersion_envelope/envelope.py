"""Fixed max distinct-denominator output envelope and independent decimal checks."""
import json,hashlib
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from fractions import Fraction as F
from benchmark import fixtures
from dispersion_fast import evaluate as candidate
from dispersion_display import evaluate,METRICS
def main():
    cases=[];checks=0
    for size,d in fixtures().items():
        exact=candidate(d)
        for p in (0,2,40):
            for mode,rm in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                r=evaluate(dict(d,places=p,mode=mode));assert all(r[k]==exact[k] for k in METRICS)
                with localcontext() as ctx:
                    ctx.prec=4096
                    def q(v):
                        x=F(v);return (Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-p),rounding=rm)
                    for k in METRICS:
                        assert Decimal(r['display'][k])==q(exact[k]);checks+=1
                    for row,x in zip(r['rows'],exact['rows']):
                        for a,b in [('display','value'),('mean_distance_display','absolute_from_mean'),('median_distance_display','absolute_from_median')]:
                            assert Decimal(row[a])==q(x[b]);checks+=1
                compact=json.dumps(r,sort_keys=True,separators=(',',':')).encode();pretty=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
                max_field=max(len(x[k]) for x in r['rows'] for k in ('value','absolute_from_mean','absolute_from_median'))
                cases.append(dict(size=int(size),places=p,mode=mode,compact_bytes=len(compact),pretty_bytes=len(pretty),compact_sha256=hashlib.sha256(compact).hexdigest(),max_exact_record_chars=max_field,exceeds_comparison_512KiB=len(compact)>524288))
    return dict(cases=cases,decimal_checks=checks,scope='Fixed distinct-denominator abstract data, 512 KiB comparison only, not a live Pocket cap or host qualification. No truncation.')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
