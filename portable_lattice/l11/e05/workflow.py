"""E05: fixed, bounded longitudinal survey evidence workflow on supplied synthetic records."""
import hashlib
import json
import sys
from collections import Counter

from portable_lattice.l10.survey_flow import report as survey_report
from portable_lattice.l11.group_split import split
from portable_lattice.l12.attrition import audit

MAX_BYTES=2*1024*1024
MAX_WAVES=64
MAX_ROSTER=1000
MAX_CELLS=16000
MAX_ROWS=16000
MAX_OUTPUT_BYTES=12*1024*1024
FIELDS={"waves","roster","observations","partitions","salt"}
SURVEY_REQUIRED={"id","wave","eligibility","invited","response_status"}
STATES=("eligible_observed","eligible_missing_no_response","eligible_missing_excluded",
        "ineligible","reported_unknown_eligibility","no_row")
ERROR='{"error":{"code":"INVALID_INPUT","message":"Expected a valid bounded E05 longitudinal survey request."}}'


def _require(cond):
    if not cond:
        raise ValueError("invalid bounded survey request")


def _stable(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _receipt(value,result):
    return {"input_format":"e05_canonical_json","input_sha256":_sha(_stable(value)),
            "result_sha256":_sha(_stable(result)),"result":result}


def _id(v):
    _require(type(v) is str and bool(v.strip()) and len(v)<=128 and len(v.encode("utf-8","strict"))<=128)
    return v


def _arr(v,limit):
    _require(type(v) is list and len(v)<=limit)
    return v


def _object(pairs):
    out={}
    for k,v in pairs:
        _require(k not in out)
        out[k]=v
    return out


def _integer(token):
    _require(len(token)<=8)
    return int(token)


def _reject(_):
    raise ValueError("unexpected numeric value")


def decode(raw):
    _require(type(raw) is bytes and len(raw)<=MAX_BYTES)
    request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                       parse_int=_integer,parse_float=_reject,parse_constant=_reject)
    _require(type(request) is dict and request.keys()==FIELDS)
    return request


def _state(row):
    if row is None:
        return "no_row"
    if row["eligibility"]=="unknown":
        return "reported_unknown_eligibility"
    if row["eligibility"]=="ineligible":
        return "ineligible"
    if row["response_status"] in ("complete","partial"):
        return "eligible_observed"
    if row["response_status"]=="excluded":
        return "eligible_missing_excluded"
    return "eligible_missing_no_response"


def run(raw):
    req=decode(raw)
    waves=[_id(w) for w in _arr(req["waves"],MAX_WAVES)]
    _require(bool(waves) and len(set(waves))==len(waves))
    roster=_arr(req["roster"],MAX_ROSTER)
    _require(len(roster)*len(waves)<=MAX_CELLS)
    ids={}
    for r in roster:
        _require(type(r) is dict and r.keys()=={"record_id","group_id"})
        rid,gid=_id(r["record_id"]),_id(r["group_id"])
        _require(rid not in ids)
        ids[rid]=gid
    observed=_arr(req["observations"],MAX_ROWS)
    by_wave={w:{} for w in waves}
    for row in observed:
        _require(type(row) is dict and SURVEY_REQUIRED<=row.keys()<=SURVEY_REQUIRED|{"exclusion_reason"})
        rid,wave=_id(row["id"]),_id(row["wave"])
        _require(rid in ids and wave in by_wave and rid not in by_wave[wave])
        by_wave[wave][rid]={k:v for k,v in row.items() if k!="wave"}
    survey={}
    known_ids=set()
    for w in waves:
        batch=[by_wave[w][rid] for rid in sorted(by_wave[w])]
        result=survey_report(batch)
        survey[w]=_receipt({"records":batch},result)
        known_ids.update(row["id"] for row in batch if row["eligibility"]!="unknown")
    assignment_input={"records":[{"record_id":rid,"group_id":ids[rid]} for rid in sorted(ids)],
                      "partitions":req["partitions"],"salt":req["salt"]}
    locked=split(**assignment_input)
    chosen={r["record_id"]:r["partition"] for r in locked["assignments"]}
    group_assignments={}
    for r in locked["assignments"]:
        gid=r["group_id"]
        if gid in group_assignments and group_assignments[gid]!=r["partition"]:
            raise RuntimeError("group lock invariant failed")
        group_assignments[gid]=r["partition"]
    projected=[]
    summaries=[]
    totals=Counter()
    partition_labels=sorted(p["partition"] for p in locked["partitions"])
    for w in waves:
        state_ids={s:[] for s in STATES}
        partitions={p:{s:0 for s in STATES} for p in partition_labels}
        known_groups={p:set() for p in partition_labels}
        for rid in sorted(ids):
            row=by_wave[w].get(rid)
            state=_state(row)
            totals[state]+=1
            state_ids[state].append(rid)
            partitions[chosen[rid]][state]+=1
            if row is not None and row["eligibility"]!="unknown":
                projected.append({"id":rid,"wave":w,"eligible":row["eligibility"]=="eligible",
                                  "observed":state=="eligible_observed"})
                known_groups[chosen[rid]].add(ids[rid])
        summaries.append({
            "wave":w,"state_counts":{s:len(v) for s,v in state_ids.items()},
            "eligible_observed_ids":state_ids["eligible_observed"],
            "eligible_missing_no_response_ids":state_ids["eligible_missing_no_response"],
            "known_eligible_excluded_ids":state_ids["eligible_missing_excluded"],
            "known_ineligible_ids":state_ids["ineligible"],
            "unknown_eligibility_ids":state_ids["reported_unknown_eligibility"],
            "no_row_ids":state_ids["no_row"],
            "per_partition":[{"partition":p,"state_counts":partitions[p],
                              "groups_with_known_records":len(known_groups[p])} for p in partition_labels],
        })
    attr_input={"waves":waves,"records":projected}
    attr=audit(attr_input)
    proj_counts={"roster":len(ids),"waves":len(waves),"supplied_rows":len(observed),
                 "projected_known":len(projected),"reported_unknown_eligibility":totals["reported_unknown_eligibility"],
                 "unreported_cells":totals["no_row"],
                 **{s:totals[s] for s in STATES[:4]}}
    projection={"counts":proj_counts,"waves":summaries,
                "roster_without_known_records":sorted(set(ids)-known_ids),
                "known_records_projected_sha256":_sha(_stable(projected))}
    waves_conserved=True
    for p,a,w in zip(summaries,attr["waves"],waves):
        c=p["state_counts"]
        result=survey[w]["result"]
        groups=result["eligibility_counts"]
        partition_counts={s:sum(q["state_counts"][s] for q in p["per_partition"]) for s in STATES}
        states_a=a["counts"]
        waves_conserved &= (
            sum(c.values())==len(ids) and partition_counts==c
            and result["total_records"]==sum(c.values())-c["no_row"]
            and groups["eligible"]==sum(c[s] for s in STATES[:3])
            and groups["ineligible"]==c["ineligible"] and groups["unknown"]==c["reported_unknown_eligibility"]
            and result["fractions"]["eligible_nonexcluded_recorded_response"]["numerator"]==c["eligible_observed"]
            and states_a["eligible_observed"]==c["eligible_observed"]
            and states_a["eligible_missing"]==c["eligible_missing_no_response"]+c["eligible_missing_excluded"]
            and states_a["ineligible"]==c["ineligible"]
            and sum(states_a.values())==len(known_ids)
        )
    conservation={
        "roster_by_wave":sum(totals.values())==len(ids)*len(waves),
        "supplied_rows":len(observed)==len(projected)+totals["reported_unknown_eligibility"],
        "known_projection":len(projected)==sum(totals[s] for s in STATES[:4])==attr["counts"]["reported_records"],
        "survey_attrition_and_partition_wave_counts":bool(waves_conserved),
        "attrition_universe":attr["counts"]["ids"]==len(known_ids),
        "group_lock_roster_and_group_counts":set(chosen)==set(ids)
             and sum(p["record_count"] for p in locked["partitions"])==len(ids)
             and sum(p["group_count"] for p in locked["partitions"])==len(set(ids.values()))
             and set(group_assignments)==set(ids.values()),
    }
    if not all(conservation.values()):
        raise RuntimeError("longitudinal evidence conservation invariant failed")
    return {
        "schema":"pocket.lattice.e05.longitudinal_survey_evidence.v1",
        "request_sha256":_sha(raw),"scope":"supplied_synthetic_records_only",
        "representativeness_verified":False,"training_performed":False,
        "permanent_attrition_inferred":False,
        "survey_by_wave":[{"wave":w,"receipt":survey[w]} for w in waves],
        "projection":projection,
        "projection_receipt":_receipt({"waves":waves,"roster":assignment_input["records"],
                                    "observations":[dict(row,wave=w) for w in waves
                                                    for _,row in sorted(by_wave[w].items())]},projection),
        "attrition":_receipt(attr_input,attr),
        "group_lock":_receipt(assignment_input,locked),"conservation":conservation,
    }


def main():
    try:
        report=run(sys.stdin.buffer.read(MAX_BYTES+1))
        payload=_stable(report)
        _require(len(payload)<=MAX_OUTPUT_BYTES)
    except (ValueError,RecursionError,OverflowError,TypeError):
        print(ERROR,file=sys.stderr)
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
