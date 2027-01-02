"""L10-B: exact sharp conditional arithmetic bounds under unknown eligibility."""
from fractions import Fraction
import hashlib
import json
import sys

from portable_lattice.l10.survey_flow import report

MAX_BYTES=1_048_576
MAX_RECORDS=5_000
METRICS={
    "eligible_complete":(False,("complete",)),
    "invited_eligible_complete":(True,("complete",)),
    "eligible_nonexcluded_recorded_response":(False,("complete","partial")),
    "invited_eligible_nonexcluded_recorded_response":(True,("complete","partial")),
}
ERROR='{"error":{"code":"INVALID_INPUT","message":"Expected a bounded synthetic survey records request."}}'


def _check(condition):
    if not condition:
        raise ValueError("invalid eligibility bounds request")


def _stable(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")


def _fraction(n,d):
    if not d:
        return None
    value=Fraction(n,d)
    return {"numerator":value.numerator,"denominator":value.denominator}


def _counts(group,invited_only,statuses):
    d=group["invited"] if invited_only else group["records"]
    n=sum(group["invited_status_counts"][s] for s in statuses)
    if not 0<=n<=d<=group["records"]:
        raise RuntimeError("L10 count conservation failed")
    return n,d


def _endpoint(n,d,s,f,z,choose_s,choose_f):
    # Non-denominator unknowns are assigned ineligible for the explicit witness;
    # either eligibility assignment would give the same endpoint ratio.
    if not (0<=choose_s<=s and 0<=choose_f<=f):
        raise RuntimeError("invalid endpoint assignment")
    nn=n+choose_s;dd=d+choose_s+choose_f
    if not 0<=nn<=dd or not dd:
        raise RuntimeError("endpoint denominator must be positive")
    return {"fraction":_fraction(nn,dd),"eligible_numerator":nn,"eligible_denominator":dd,
            "unknown_eligible_successes":choose_s,"unknown_eligible_failures":choose_f,
            "unknown_eligible_nondenominator":0,
            "unknown_ineligible_successes":s-choose_s,"unknown_ineligible_failures":f-choose_f,
            "unknown_ineligible_nondenominator":z,
            "unknown_eligibility_assigned_count":s+f+z}


def _metric(eligible,unknown,invited_only,statuses):
    n,d=_counts(eligible,invited_only,statuses)
    successes,denom=_counts(unknown,invited_only,statuses)
    failures=denom-successes
    outside=unknown["records"]-denom
    valid=d+denom>0
    lower=upper=None
    if valid:
        # With known denominator positive, all unknown failures minimize and all
        # unknown successes maximize. With zero known denominator, choose one
        # class with positive count if the preferred endpoint would be undefined.
        if d or failures:
            lower=_endpoint(n,d,successes,failures,outside,0,failures)
        else:
            lower=_endpoint(n,d,successes,failures,outside,successes,0)
        if d or successes:
            upper=_endpoint(n,d,successes,failures,outside,successes,0)
        else:
            upper=_endpoint(n,d,successes,failures,outside,0,failures)
    return {
        "denominator_scope":"invited_eligible" if invited_only else "all_eligible",
        "recorded_numerator_statuses":list(statuses),
        "known_baseline":{"eligible_numerator":n,"eligible_denominator":d,"fraction":_fraction(n,d)},
        "unknown_categories":{"successes_if_eligible":successes,"failures_if_eligible":failures,
                              "outside_denominator_even_if_eligible":outside,"total":unknown["records"]},
        "undefined_assignment_possible":d==0,
        "valid_assignment_available":valid,
        "minimum":lower,"maximum":upper,
        "bound_scope":"conditional_on_positive_denominator",
    }


def bounds(records):
    """Arithmetic extrema over independent unknown eligibility assignments."""
    _check(type(records) is list and len(records)<=MAX_RECORDS)
    survey=report(records)
    groups=survey["by_eligibility"]
    if (sum(x["records"] for x in groups.values())!=len(records)
            or sum(x["invited"] for x in groups.values())!=survey["total_invited"]):
        raise RuntimeError("L10 count conservation failed")
    return {
        "schema":"pocket.lattice.l10-b.unknown_eligibility_bounds.v1",
        "scope":"supplied_synthetic_survey_records_only",
        "known_eligibility_fixed":True,"unknown_assignments_independent_by_assumption":True,
        "invitation_and_recorded_response_fixed":True,
        "sharp_under_declared_assignment_assumptions":True,
        "probability_estimated":False,"population_rate_estimated":False,
        "causal_effect_verified":False,"source_completeness_verified":False,
        "total_records":len(records),"eligibility_counts":survey["eligibility_counts"],
        "survey_flow_report_sha256":hashlib.sha256(_stable(survey)).hexdigest(),
        "metrics":{key:_metric(groups["eligible"],groups["unknown"],inv,status)
                   for key,(inv,status) in METRICS.items()},
    }


def _object(pairs):
    obj={}
    for k,v in pairs:
        _check(k not in obj)
        obj[k]=v
    return obj


def _reject(_):
    raise ValueError("unexpected numeric value")


def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_BYTES)
    spec=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                    parse_int=_reject,parse_float=_reject,parse_constant=_reject)
    _check(type(spec) is dict and spec.keys()=={"records"})
    return bounds(spec["records"])


def main():
    try:
        payload=_stable(run(sys.stdin.buffer.read(MAX_BYTES+1)))
    except (ValueError,RecursionError,OverflowError,TypeError):
        print(ERROR,file=sys.stderr)
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
