"""AQ10 V3-C explicit, independent monotone contingency packages. No composition or selection."""
import copy,hashlib,json,re,subprocess,sys
from pathlib import Path
PIN="26601e625c3af3a50f4c75596f7799250bcd16e186417fee4c42fc6d4d2d04d9"
COMMIT="16d5ed6d3beda42f0102a967256a468d4d9a1f4c"
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,47}")
FIELDS={"min_units":("constraints",False),"max_units":("constraints",True),"max_worst_cost_cents":("constraints",True),"reserve_per_unit_cents":("uncertainty",False),"fixed_reserve_cents":("uncertainty",False)}
def require(ok,reason="invalid_request"):
    if not ok:raise ValueError(reason)
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d);d[k]=v
    return d
def invalid_constant(_):raise ValueError("invalid_request")
def canonical(q):return json.dumps(q,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(q):return hashlib.sha256(canonical(q).encode()).hexdigest()
def upstream(q):
    path=Path(__file__).resolve().with_name("pinned_profile_comparison.py")
    require(hashlib.sha256(path.read_bytes()).hexdigest()==PIN,"pinned_source_mismatch")
    p=subprocess.run([sys.executable,"-B",str(path)],input=canonical(q).encode(),capture_output=True,timeout=30)
    require(p.returncode==0,"upstream_refusal")
    r=json.loads(p.stdout,object_pairs_hook=unique,parse_constant=invalid_constant)
    require(r["schema"]=="aq10.materials-profile-comparison.v1" and r["same_nominal_workbook_verified"] is True)
    require(r["comparison"]["selected_id"] is None)
    return r
def build(q):
    require(type(q) is dict and set(q)=={"baseline","alternatives"})
    b=q["baseline"];require(type(b) is dict and set(b)=={"assumptions","profiles"})
    require(type(b["profiles"]) is list and 2<=len(b["profiles"])<=8 and all(type(p) is dict and type(p.get("id")) is str for p in b["profiles"]))
    b={"assumptions":b["assumptions"],"profiles":sorted(b["profiles"],key=lambda p:p["id"])}
    base=upstream(b)
    require(base["comparison"]["status"]=="no_common_feasible","baseline_already_common_feasible")
    require(base["comparison"]["common_feasible_ids"]==[])
    options=q["alternatives"];require(type(options) is list and 1<=len(options)<=8)
    known={p["id"]:p for p in b["profiles"]}
    prepared=[];ids=set()
    for option in options:
        require(type(option) is dict and set(option)=={"id","changes"})
        aid=option["id"];require(type(aid) is str and ID.fullmatch(aid) and aid not in ids);ids.add(aid)
        edits=option["changes"];require(type(edits) is list and 1<=len(edits)<=len(FIELDS)*len(known))
        seen=set();changes=[];replacement=copy.deepcopy(b);pmap={p["id"]:p for p in replacement["profiles"]}
        for e in edits:
            require(type(e) is dict and set(e)=={"profile_id","field","value"})
            pid,f,v=e["profile_id"],e["field"],e["value"]
            require(type(pid) is str and pid in known and type(f) is str and f in FIELDS and type(v) is int)
            require((pid,f) not in seen);seen.add((pid,f))
            bucket,increase=FIELDS[f];before=known[pid][bucket][f]
            require(v>before if increase else 0<=v<before,"not_strict_relaxation")
            # Rejected out-of-contract values are checked by the exact upstream.
            pmap[pid][bucket][f]=v
            changes.append({"profile_id":pid,"field":f,"old_value":before,"new_value":v})
        changes.sort(key=lambda e:(e["profile_id"],e["field"]))
        prepared.append((aid,changes,replacement))
    results=[]
    for aid,changes,replacement in sorted(prepared):
        r=upstream(replacement)
        require(r["nominal_workbook_base64"]==base["nominal_workbook_base64"] and r["nominal_workbook_sha256"]==base["nominal_workbook_sha256"] and r["scenario_identities"]==base["scenario_identities"],"nominal_identity_changed")
        for p,bp in zip(r["profiles"],base["profiles"]):
            require(p["id"]==bp["id"] and set(bp["feasible_ids"]).issubset(p["feasible_ids"]),"nonmonotone_feasibility")
        common=r["comparison"]["common_feasible_ids"]
        results.append({"id":aid,"changes":changes,"changed_field_count":len(changes),"status":"restores_common_feasibility" if common else "still_no_common_feasible","common_feasible_ids":common,"nominal_workbook_sha256":r["nominal_workbook_sha256"],"profile_comparison_full_sha256":digest(r),"profile_comparison_input_sha256":digest(replacement),"profiles":r["profiles"]})
    feasible=[x for x in results if x["common_feasible_ids"]]
    minimum=min((x["changed_field_count"] for x in feasible),default=None)
    return {"schema":"aq10.materials-contingency.v1","baseline":base,"baseline_input_sha256":digest(b),"baseline_receipt_sha256":digest(base),"alternatives":results,"minimum_changed_fields":minimum,"minimum_change_alternative_ids":[x["id"] for x in feasible if x["changed_field_count"]==minimum],"selected_alternative_id":None,"pin":{"commit":COMMIT,"profile_comparison_sha256":PIN},"disclaimer":"Only independently supplied complete monotonically relaxing packages are compared. Changed-field count is not magnitude, risk, cost, preference, advice or a recommendation. Ties remain visible; no combination, manufactured relaxation, selection, spreadsheet formula evaluation or changes to the nominal workbook."}
def main():
    try:
        raw=sys.stdin.buffer.read(65537);require(len(raw)<=65536)
        q=json.loads(raw.decode(),object_pairs_hook=unique,parse_constant=invalid_constant)
        print(canonical(build(q)));return 0
    except (ValueError,TypeError,OverflowError,KeyError,UnicodeError,RecursionError,OSError,subprocess.TimeoutExpired) as e:
        reason=str(e) if str(e) in {"pinned_source_mismatch","upstream_refusal","baseline_already_common_feasible","not_strict_relaxation","nominal_identity_changed","nonmonotone_feasibility"} else "invalid_request"
        print(canonical({"error":reason}));return 2
if __name__=="__main__":sys.exit(main())
