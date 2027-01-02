"""Exact supplied paired complete-case support without inferred row identity."""
import hashlib,json,sys,types
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l06/frontier-stability/frontier_stability.py': {'bytes': 7606, 'git_blob': '53f5759fcb1a9b7d6983ffab7a6f0196920f7f73', 'sha256': '5b8ef6b3fcf60796f3b7d4245880fdf5bb22a70574ed475b20031a7f0346dbc5'}, 'portable_lattice/l06/missingness.py': {'bytes': 6459, 'git_blob': '5480f583f5a1188ffa47b9cbc346a259677da936', 'sha256': 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'}, 'portable_lattice/l06/observed-frontier/observed_frontier.py': {'bytes': 8842, 'git_blob': '8656165fdf1dadb0ec93febbdee6c7414e33d269', 'sha256': 'dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce'}}
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
def need(x):
    if not x:bad("INVARIANT_FAILURE")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(v):return hashlib.sha256(canon(v).encode("ascii")).hexdigest()
buffers={}
try:
    for path,pin in PINS.items():
        with (ROOT/path).open("rb") as f:b=f.read(pin["bytes"]+1)
        if len(b)!=pin["bytes"] or hashlib.sha256(b).hexdigest()!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[path]=b
except (OSError,Refused):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
path="portable_lattice/l06/frontier-stability/frontier_stability.py"
B=types.ModuleType("_reviewed_l06_frontier_stability");B.__file__=str(ROOT/path)
exec(compile(buffers[path],B.__file__,"exec",dont_inherit=True),B.__dict__)
del buffers
STATES=("absent","null","observed")
def state(row,k):return "absent" if k not in row else "null" if row[k] is None else "observed"
def rate(n,d):return None if not d else dict(numerator=n,denominator=d)
def audit(req):
    if type(req) is not dict or set(req)!={"stability_request","stability_receipt_sha256","selected_optional_columns","row_correspondences","paired_thresholds"} or len(canon(req).encode("ascii"))>524288:bad()
    r=req["stability_request"]
    try:actual=B.audit(r)
    except B.Refused as x:bad(str(x))
    if digest(actual)!=req["stability_receipt_sha256"]:bad("RECEIPT_BINDING")
    cols=req["selected_optional_columns"]
    if type(cols) is not list or len(cols)>8 or any(type(k) is not str for k in cols) or len(set(cols))!=len(cols):bad("SUBSET_GATE")
    cols=sorted(cols);chosen=next((x for x in actual["subsets"] if x["optional_columns"]==cols),None)
    if chosen is None:bad("SUBSET_GATE")
    fields=sorted(actual["contract"]["required_columns"]+cols);group_order=actual["support_vector_strata"]
    before={g["stratum_id"]:g["rows"] for g in r["before"]["strata"]};after={g["stratum_id"]:g["rows"] for g in r["after"]["strata"]}
    need(set(group_order)==set(before)==set(after))
    pairs=req["row_correspondences"];thresholds=req["paired_thresholds"]
    if type(pairs) is not list or len(pairs)>256 or type(thresholds) is not list or len(thresholds)!=len(group_order):bad("PAIR_GATE")
    paired={g:[] for g in group_order};seen_b=set();seen_a=set()
    for p in pairs:
        if type(p) is not dict or set(p)!={"stratum_id","before_index","after_index"}:bad("PAIR_GATE")
        g,i,j=p["stratum_id"],p["before_index"],p["after_index"]
        if type(g) is not str or g not in paired or type(i) is not int or type(j) is not int or not 0<=i<len(before[g]) or not 0<=j<len(after[g]) or (g,i) in seen_b or (g,j) in seen_a:bad("PAIR_GATE")
        seen_b.add((g,i));seen_a.add((g,j));paired[g].append((i,j))
    minimum={}
    for t in thresholds:
        if type(t) is not dict or set(t)!={"stratum_id","minimum_both_complete"}:bad("THRESHOLD_GATE")
        g,k=t["stratum_id"],t["minimum_both_complete"]
        if type(g) is not str or g not in paired or g in minimum or (k is not None and (type(k) is not int or not 0<=k<=256)):bad("THRESHOLD_GATE")
        minimum[g]=k
    need(set(minimum)==set(group_order))
    bs=digest(r["before"]);ats=digest(r["after"]);out=[]
    for idx,g in enumerate(group_order):
        br,ar=before[g],after[g];rel=sorted(paired[g]);n=len(rel)
        ub=[i for i in range(len(br)) if (g,i) not in seen_b];ua=[j for j in range(len(ar)) if (g,j) not in seen_a]
        # Independent direct exact cell state and complete-case condition.
        bc=[all(state(row,k)=="observed" for k in fields) for row in br];ac=[all(state(row,k)=="observed" for k in fields) for row in ar]
        pair_table=dict(both=0,before_only=0,after_only=0,neither=0)
        for i,j in rel:
            tag="both" if bc[i] and ac[j] else "before_only" if bc[i] else "after_only" if ac[j] else "neither"
            pair_table[tag]+=1
        un_b=sum(bc[i] for i in ub);un_a=sum(ac[j] for j in ua);b_count=sum(bc);a_count=sum(ac)
        need(sum(pair_table.values())==n and n+len(ub)==len(br) and n+len(ua)==len(ar))
        need(b_count==chosen["before_support"][idx]==pair_table["both"]+pair_table["before_only"]+un_b and a_count==chosen["after_support"][idx]==pair_table["both"]+pair_table["after_only"]+un_a)
        delta=pair_table["after_only"]-pair_table["before_only"];un_delta=un_a-un_b
        need(a_count-b_count==chosen["support_delta"][idx]==delta+un_delta)
        den=actual["stratum_denominators"][idx];need(den["stratum_id"]==g and den["before_rows"]==len(br) and den["after_rows"]==len(ar))
        fb=actual["before_frontier"]["strata"][idx];fa=actual["after_frontier"]["strata"][idx]
        need(fb["stratum_id"]==fa["stratum_id"]==g and fb["row_count"]==len(br) and fa["row_count"]==len(ar))
        all_b={x["column"]:x for x in fb["column_counts"]};all_a={x["column"]:x for x in fa["column_counts"]}
        transitions=[]
        for k in fields:
            matrix=[[0]*3 for _ in STATES]
            for i,j in rel:matrix[STATES.index(state(br[i],k))][STATES.index(state(ar[j],k))]+=1
            b_un=Counter(state(br[i],k) for i in ub);a_un=Counter(state(ar[j],k) for j in ua)
            need(sum(sum(row) for row in matrix)==n)
            for t,st in enumerate(STATES):
                need(sum(matrix[t])+b_un[st]==all_b[k][st] and sum(row[t] for row in matrix)+a_un[st]==all_a[k][st])
            transitions.append(dict(column=k,matrix=matrix,unpaired_before=[b_un[s] for s in STATES],unpaired_after=[a_un[s] for s in STATES]))
        out.append(dict(stratum_id=g,before_rows=len(br),after_rows=len(ar),before_complete_support=b_count,after_complete_support=a_count,support_delta=a_count-b_count,paired_rows=n,paired_completeness=pair_table,paired_both_rate=rate(pair_table["both"],n),paired_minimum_complete=minimum[g],paired_threshold_met=None if minimum[g] is None else pair_table["both"]>=minimum[g],snapshot_minimum_complete=fb["minimum_complete"],unpaired_before=dict(rows=len(ub),complete=un_b,incomplete=len(ub)-un_b),unpaired_after=dict(rows=len(ua),complete=un_a,incomplete=len(ua)-un_a),delta_decomposition=dict(paired_gain_minus_loss=delta,unpaired_after_minus_before=un_delta),field_transitions=transitions))
    need(digest(r["before"])==bs and digest(r["after"])==ats)
    canonical_pairs=sorted(pairs,key=lambda p:(p["stratum_id"],p["before_index"],p["after_index"]))
    output=dict(schema="pocket.lattice.l06.paired_complete_case_support.v1",scope="Caller explicit partial one-to-one ordinal correspondence within each supplied stratum only; no inferred identity, actual transition causality, imputation, population inference or selection.",stability_receipt_sha256=digest(actual),before_snapshot_sha256=bs,after_snapshot_sha256=ats,request_sha256=digest(req),pairing_sha256=digest(canonical_pairs),selected_optional_columns=cols,field_state_order=list(STATES),paired_total=len(pairs),strata=out,dependency_pins=PINS)
    if len(canon(output).encode("ascii"))>4*1024*1024:bad("OUTPUT_CAP")
    return output
def main():
    try:
        raw=sys.stdin.buffer.read(524289)
        if len(raw)>524288:bad()
        m=B.up.missingness
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=m._object,parse_int=m._integer,parse_float=m._real,parse_constant=m._constant)
        result=audit(req)
    except Refused as x:
        print(canon({"error":str(x)}),file=sys.stderr);return 2
    except (ValueError,TypeError,RuntimeError,UnicodeError,KeyError,RecursionError,OverflowError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    print(canon(result));return 0
if __name__=="__main__":raise SystemExit(main())
