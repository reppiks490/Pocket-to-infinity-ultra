"""Exact bounded complete-case support/cost frontier, no actual column selection."""
import hashlib
import json
from pathlib import Path
import sys
import types

# Only the exact previously reviewed fixed sibling bytes may activate.
MISSINGNESS_SHA256="ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"
MISSINGNESS_BYTES=6459

def _reviewed_missingness():
    path=Path(__file__).resolve().parent.parent/"missingness.py"
    try:
        with path.open("rb") as stream:
            source=stream.read(MISSINGNESS_BYTES+1)
    except OSError:
        raise ValueError("reviewed_dependency_mismatch") from None
    if len(source)!=MISSINGNESS_BYTES or hashlib.sha256(source).hexdigest()!=MISSINGNESS_SHA256:
        raise ValueError("reviewed_dependency_mismatch")
    # Execute the same in-memory verified bytes, not an import or bytecode cache.
    # No caller controls the path, digest, module name or executed source bytes.
    module=types.ModuleType("_l06_fixed_reviewed_missingness")
    module.__file__=str(path)
    exec(compile(source,str(path),"exec",dont_inherit=True),module.__dict__)
    return module

try:
    missingness=_reviewed_missingness()
except ValueError:
    if __name__=="__main__":
        print('{"error":{"code":"DEPENDENCY_MISMATCH","message":"Exact reviewed L06 dependency required."}}',file=sys.stderr)
        raise SystemExit(2)
    raise

MAX_OPTIONAL=12
MAX_STRATA=8
MAX_COST=(1<<31)-1
MAX_OUTPUT=8*1024*1024
MAX_PAIR_CHECKS=(1<<MAX_OPTIONAL)*((1<<MAX_OPTIONAL)-1)//2

def _check(c):
    if not c:raise ValueError("invalid observed frontier request")
def _keys(v,keys):_check(type(v) is dict and set(v)==set(keys))
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def _hash(v):return hashlib.sha256(_canon(v)).hexdigest()
def _count(v,limit):_check(type(v) is int and 0<=v<=limit);return v

def audit(q):
    _keys(q,("required_columns","candidates","strata"))
    required=q["required_columns"];candidates=q["candidates"];strata=q["strata"]
    _check(type(required) is list and len(required)<=missingness.MAX_COLUMNS)
    _check(type(candidates) is list and len(candidates)<=MAX_OPTIONAL)
    _check(1<=len(required)+len(candidates)<=missingness.MAX_COLUMNS)
    for c in required:missingness._text(c,missingness.MAX_KEY_BYTES,"column name")
    _check(len(required)==len(set(required)));required=sorted(required)
    costs={}
    for c in candidates:
        _keys(c,("column","cost"));name=c["column"]
        missingness._text(name,missingness.MAX_KEY_BYTES,"column name")
        _check(name not in costs and name not in required)
        costs[name]=_count(c["cost"],MAX_COST)
    names=sorted(costs);k=len(names);count=1<<k
    columns=required+names
    _check(type(strata) is list and 1<=len(strata)<=MAX_STRATA)
    ids=set();ordered=[];all_rows=[]
    for s in strata:
        _keys(s,("stratum_id","minimum_complete","rows"))
        sid=s["stratum_id"];missingness._text(sid,missingness.MAX_KEY_BYTES,"stratum id")
        _check(bool(sid.strip()) and sid not in ids);ids.add(sid)
        minimum=_count(s["minimum_complete"],missingness.MAX_ROWS)
        rows=s["rows"];_check(type(rows) is list and len(rows)<=missingness.MAX_ROWS)
        all_rows.extend(rows);_check(len(all_rows)<=missingness.MAX_ROWS)
        ordered.append((sid,minimum,rows))
    ordered.sort(key=lambda s:s[0])
    # Actual pinned root validates full combined domain including unused fields,
    # exact 3-state patterns and combined canonical byte budget.
    combined=missingness.report(all_rows,columns)
    tables=[];stratum_summary=[];additions=0
    for sid,minimum,rows in ordered:
        r=missingness.report(rows,columns)
        masks=[0]*count
        for p in r["patterns"]:
            states=p["states"]
            if all(s=="OBSERVED" for s in states[:len(required)]):
                mask=sum(1<<j for j,s in enumerate(states[len(required):]) if s=="OBSERVED")
                masks[mask]+=p["count"]
        # Superset zeta transform: for each candidate subset, count rows whose
        # observed-mask is a superset; exact absent/null both fail completeness.
        for j in range(k):
            bit=1<<j
            for mask in range(count):
                if not mask&bit:
                    masks[mask]+=masks[mask|bit];additions+=1
        if not 0<=masks[0]<=len(rows):raise RuntimeError("support conservation")
        for mask in range(count):
            if masks[mask]<0 or masks[mask]>masks[0]:raise RuntimeError("support conservation")
        tables.append(masks)
        stratum_summary.append(dict(stratum_id=sid,minimum_complete=minimum,row_count=len(rows),
                                    required_complete=masks[0],column_counts=r["column_counts"],
                                    upstream_report_sha256=_hash(r)))
    minimums=[s[1] for s in ordered]
    required_support=[t[0] for t in tables]
    required_feasible=all(x>=y for x,y in zip(required_support,minimums))
    by_size=[[] for _ in range(k+1)]
    for mask in range(count):
        cols=[c for j,c in enumerate(names) if mask&(1<<j)]
        support=[t[mask] for t in tables]
        if all(x>=y for x,y in zip(support,minimums)):
            by_size[len(cols)].append(dict(optional_columns=cols,optional_cost=sum(costs[c] for c in cols),complete_support=support))
    pair_checks=0
    def dominates(a,b,strict_cardinality=False):
        nonlocal pair_checks
        pair_checks+=1
        if pair_checks>MAX_PAIR_CHECKS:raise RuntimeError("dominance work bound exceeded")
        return a["optional_cost"]<=b["optional_cost"] and all(x>=y for x,y in zip(a["complete_support"],b["complete_support"])) and (strict_cardinality or a["optional_cost"]<b["optional_cost"] or a["complete_support"]!=b["complete_support"])
    per=[]
    for sz,entries in enumerate(by_size):
        # In this order, any same-size dominator must precede its target.
        sorted_entries=sorted(entries,key=lambda a:(a["optional_cost"],tuple(-i for i in a["complete_support"]),a["optional_columns"]))
        frontier=[]
        for candidate in sorted_entries:
            if not any(dominates(a,candidate) for a in frontier):frontier.append(candidate)
        per.append(dict(optional_count=sz,feasible_subset_count=len(entries),subsets=sorted(frontier,key=lambda a:a["optional_columns"])))
    # Any global dominator can be replaced by a nondominated same-size entry.
    # Scan larger cardinalities first; never recompare same-cardinality pairs.
    global_entries=[]
    for group in reversed(per):
        earlier=list(global_entries)
        global_entries.extend(b for b in group["subsets"] if not any(dominates(a,b,True) for a in earlier))
    global_entries.sort(key=lambda a:(len(a["optional_columns"]),a["optional_columns"]))
    return dict(schema="pocket.lattice.l06.complete_case_frontier.v1",
        scope="supplied observed scalar records; no imputation or actual column selection",
        support_definition="all required and included optional columns present and nonnull",
        objectives=dict(per_cardinality="minimize exact optional cost and maximize every stratum support",
                        global_frontier="add maximization of optional column count",
                        ties="retain distinct equal-objective subsets"),
        required_columns=required,candidates=[dict(column=c,cost=costs[c]) for c in names],strata=stratum_summary,
        required_complete_support=required_support,required_feasible=required_feasible,
        evaluated_subset_count=count,feasible_subset_count=sum(len(x) for x in by_size),
        frontier_by_optional_count=per,global_frontier=global_entries,
        support_vector_strata=[s[0] for s in ordered],actual_selection_performed=False,
        imputation_performed=False,population_inference_verified=False,
        upstream_combined_report_sha256=_hash(combined),
        work=dict(subset_transform_additions=additions,dominance_pair_checks=pair_checks,
                  dominance_pair_check_limit=MAX_PAIR_CHECKS))

def run(raw):
    _check(type(raw) is bytes and len(raw)<=missingness.MAX_BYTES)
    return audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=missingness._object,
                            parse_int=missingness._integer,parse_float=missingness._real,parse_constant=missingness._constant))
def main():
    try:
        out=_canon(run(sys.stdin.buffer.read(missingness.MAX_BYTES+1)))
        _check(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,RecursionError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a bounded complete-case frontier request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(out+b"\n");return 0

if __name__=="__main__":raise SystemExit(main())
