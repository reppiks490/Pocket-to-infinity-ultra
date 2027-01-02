"""L12-B: explicit-roster selected-wave balanced cohort intersection."""
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

SOURCE_SHA256="036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"
SOURCE_BYTES=4857
ORIGIN_L20_SHA256="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
MAX_ROSTER=512
MAX_WAVES=64
MAX_SELECTED_WAVES=16
MAX_RECORDS=8192
MAX_LABEL_BYTES=128
MAX_INPUT_BYTES=1_048_576
MAX_OUTPUT_BYTES=4_194_304
O="eligible_observed"
M="eligible_missing"
I="ineligible"
U="unknown"
STATES=(O,M,I,U)
ELIGIBLE={O,M}
CLASSES=("balanced_observed","known_eligible_missing","unknown_eligibility","ineligible")


def stable(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,
                      separators=(",",":")).encode("ascii")


def _digest(value):
    return hashlib.sha256(stable(value)).hexdigest()


def verify_source_pin():
    p=Path(__file__).resolve().parents[1]/"attrition.py"
    if (not p.is_file() or p.resolve()!=p or p.stat().st_size!=SOURCE_BYTES or
            hashlib.sha256(p.read_bytes()).hexdigest()!=SOURCE_SHA256):
        raise RuntimeError("pinned L12 source mismatch")
    return SOURCE_SHA256


def _require(ok):
    if not ok:raise RuntimeError("L12 audit/cohort invariant failed")


def _label(value):
    if type(value) is not str or len(value)>MAX_LABEL_BYTES or not value.strip():
        raise ValueError("invalid literal label")
    try:
        if len(value.encode("utf-8","strict"))>MAX_LABEL_BYTES:
            raise ValueError("label exceeds UTF-8 byte bound")
    except UnicodeError:raise ValueError("invalid label Unicode") from None
    return value


def _ratio(n,d):
    return {"numerator":n,"denominator":d,"ratio":str(Fraction(n,d)) if d else None}


def _input_budget(roster,waves,selected,records):
    encoder=json.JSONEncoder(ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":"))
    n=0
    for chunk in encoder.iterencode({"roster":roster,"waves":waves,"selected_waves":selected,"records":records}):
        n+=len(chunk)
        if n>MAX_INPUT_BYTES:raise ValueError("canonical input exceeds byte limit")


def balanced(roster,waves,selected_waves,records):
    """Audit an explicitly complete-as-supplied roster and selected ordered waves."""
    if type(roster) is not list or len(roster)>MAX_ROSTER:
        raise ValueError("roster exceeds limit or is not array")
    ids=[_label(v) for v in roster]
    if len(set(ids))!=len(ids):raise ValueError("duplicate roster id")
    ids.sort()
    if type(waves) is not list or not 1<=len(waves)<=MAX_WAVES:
        raise ValueError("invalid declared waves")
    declared=[_label(w) for w in waves]
    order={w:i for i,w in enumerate(declared)}
    if len(order)!=len(declared):raise ValueError("duplicate declared wave")
    if type(selected_waves) is not list or not 1<=len(selected_waves)<=MAX_SELECTED_WAVES:
        raise ValueError("invalid selected wave count")
    selected=[_label(w) for w in selected_waves]
    if len(set(selected))!=len(selected) or any(w not in order for w in selected):
        raise ValueError("selected wave must be distinct and declared")
    indices=[order[w] for w in selected]
    if indices!=sorted(indices):raise ValueError("selected wave order must follow declaration")
    if type(records) is not list or len(records)>MAX_RECORDS:
        raise ValueError("record limit exceeded or not array")
    pin=verify_source_pin()
    # Original L12 validates every supplied record, including unselected waves.
    from portable_lattice.l12.attrition import audit
    original=audit({"waves":declared,"records":records})
    roster_set=set(ids)
    for row in records:
        if row["id"] not in roster_set:raise ValueError("record id outside declared roster")
    _input_budget(ids,declared,selected,records)

    reported={row["id"] for row in records}
    never=[pid for pid in ids if pid not in reported]
    lookup={(r["id"],r["wave"]):O if r["observed"] else M if r["eligible"] else I for r in records}
    _require(len(lookup)==len(records) and original["counts"]["ids"]==len(reported) and
             original["counts"]["reported_records"]==len(records) and
             [s["wave"] for s in original["waves"]]==declared)
    original_by_wave={s["wave"]:s for s in original["waves"]}
    n=len(ids)
    vectors={}
    classes=dict.fromkeys(CLASSES,0)
    rows=[]
    excluded=[]
    all_eligible=[]
    all_observed=[]
    for pid in ids:
        states=[lookup.get((pid,w),U) for w in selected]
        vectors[pid]=states
        flags={"any_ineligible":I in states,"any_unknown":U in states,"any_eligible_missing":M in states}
        eligible=all(s in ELIGIBLE for s in states)
        observed=all(s==O for s in states)
        classification=("ineligible" if flags["any_ineligible"] else
                        "unknown_eligibility" if flags["any_unknown"] else
                        "known_eligible_missing" if flags["any_eligible_missing"] else "balanced_observed")
        classes[classification]+=1
        if eligible:all_eligible.append(pid)
        if observed:all_observed.append(pid)
        else:
            excluded.append({"id":pid,"classification":classification,
                             "nonobserved_waves":[{"wave":w,"state":s} for w,s in zip(selected,states) if s!=O]})
        rows.append({"id":pid,"states":states,"classification":classification,
                     "all_eligible":eligible,"all_observed":observed,"flags":flags,
                     "never_reported":pid not in reported})
    _require(sum(classes.values())==n and classes["balanced_observed"]==len(all_observed) and
             classes["balanced_observed"]+classes["known_eligible_missing"]==len(all_eligible) and
             len(excluded)+len(all_observed)==n)

    wave_audits=[]
    eligible_sets=[]
    observed_sets=[]
    for j,w in enumerate(selected):
        counts=dict.fromkeys(STATES,0)
        for pid in ids:counts[vectors[pid][j]]+=1
        actual=original_by_wave[w]
        reference=actual["counts"]
        expected=dict(reference)
        expected[U]+=len(never)
        e=counts[O]+counts[M]
        _require(counts==expected and sum(counts.values())==n and
                 sum(reference.values())==len(reported) and actual["eligible_denominator"]==e and
                 actual["observed_fraction"]=={"numerator":counts[O],"denominator":e})
        eligible_sets.append({pid for pid in ids if vectors[pid][j] in ELIGIBLE})
        observed_sets.append({pid for pid in ids if vectors[pid][j]==O})
        wave_audits.append({"wave":w,"counts":counts,"l12_reported_counts":reference,
                            "never_reported_unknown_addition":len(never),"eligible_denominator":e,
                            "observed_fraction":_ratio(counts[O],e)})
    _require(set.intersection(*eligible_sets)==set(all_eligible) and
             set.intersection(*observed_sets)==set(all_observed))
    pairs=[]
    for i,left in enumerate(selected):
        for j in range(i+1,len(selected)):
            eligible=sorted(eligible_sets[i]&eligible_sets[j])
            observed=sorted(observed_sets[i]&observed_sets[j])
            _require(set(observed)<=set(eligible))
            pairs.append({"left_wave":left,"right_wave":selected[j],
                          "eligible_both_ids":eligible,"observed_both_ids":observed,
                          "eligible_both_count":len(eligible),"observed_both_count":len(observed),
                          "observed_both_of_eligible_both":_ratio(len(observed),len(eligible)),
                          "observed_both_of_roster":_ratio(len(observed),n)})
    result={"schema":"pocket.lattice.l12b.balanced_panel.v1","l12_source_sha256":pin,
            "l12_full_audit_sha256":_digest(original),"roster_scope":"declared_roster_complete_as_supplied",
            "observation_only":True,"source_completeness_verified":False,
            "declared_waves":declared,"selected_waves":selected,
            "counts":{"roster":n,"reported_ids":len(reported),"never_reported_ids":len(never),
                      "reported_records":len(records),"all_eligible":len(all_eligible),
                      "all_observed":len(all_observed),"excluded":len(excluded)},
            "classification_counts":classes,"id_states":rows,"excluded_witnesses":excluded,
            "cohorts":{"all_eligible_ids":all_eligible,"balanced_observed_ids":all_observed,
                       "never_reported_ids":never},
            "selected_wave_audits":wave_audits,"pairs":pairs,
            "fractions":{"all_eligible_of_roster":_ratio(len(all_eligible),n),
                         "balanced_of_roster":_ratio(len(all_observed),n),
                         "balanced_of_all_eligible":_ratio(len(all_observed),len(all_eligible))}}
    if len(stable(result))>MAX_OUTPUT_BYTES:raise ValueError("output byte limit exceeded")
    return result


def _object(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError("duplicate JSON key")
        obj[k]=v
    return obj


def _number(_):
    raise ValueError("unexpected numeric JSON value")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_INPUT_BYTES:raise ValueError("input byte bound exceeded")
    try:
        obj=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                       parse_int=_number,parse_float=_number,parse_constant=_number)
    except (ValueError,UnicodeError,RecursionError,OverflowError):
        raise ValueError("invalid JSON transport") from None
    if type(obj) is not dict or set(obj)!={"roster","waves","selected_waves","records"}:
        raise ValueError("invalid balanced panel envelope")
    return obj


def main():
    try:
        result=balanced(**decode(sys.stdin.buffer.read(MAX_INPUT_BYTES+1)))
        payload=stable(result)
    except (ValueError,OverflowError,RecursionError):
        sys.stderr.buffer.write(b'{"error":{"code":"INVALID_INPUT","message":"Expected valid bounded roster, wave subset and panel records."}}\n')
        return 2
    except (RuntimeError,OSError,ImportError,KeyError,TypeError):
        sys.stderr.buffer.write(b'{"error":{"code":"INTEGRITY_FAILURE","message":"Pinned source or panel invariant failed."}}\n')
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0

if __name__=="__main__":raise SystemExit(main())
