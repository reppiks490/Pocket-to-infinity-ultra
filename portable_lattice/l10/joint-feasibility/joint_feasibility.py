"""Exact defined-pair conjunction feasibility under supplied coupled assignments."""
import builtins
from fractions import Fraction
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import sys
import types

PINS=(
    ("survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"),
    ("bounds/eligibility_bounds.py",5831,"cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8"),
    ("coupled-wave-bounds/coupled_bounds.py",8236,"eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b"),
)
def _reviewed():
    root=Path(__file__).resolve().parent.parent
    sources=[]
    # Verify the complete literal closure before activating *any* dependency.
    for relative,size,digest in PINS:
        path=root/relative
        try:
            with path.open("rb") as stream:source=stream.read(size+1)
        except OSError:raise ValueError("reviewed_dependency_mismatch") from None
        if len(source)!=size or hashlib.sha256(source).hexdigest()!=digest:
            raise ValueError("reviewed_dependency_mismatch")
        sources.append((path,source))
    survey=types.ModuleType("_l10_reviewed_survey")
    bounds=types.ModuleType("_l10_reviewed_bounds")
    coupled=types.ModuleType("_l10_reviewed_coupled")
    # Exact fixed imports in the three reviewed sources, no sys.modules or
    # sys.path lookup for local dependencies and no bytecode-cache activation.
    local={
        "portable_lattice.l10":types.SimpleNamespace(survey_flow=survey),
        "portable_lattice.l10.survey_flow":survey,
        "portable_lattice.l10.bounds":types.SimpleNamespace(eligibility_bounds=bounds),
    }
    # A inserts its root in sys.path at top-level; supply an inert local path
    # copy so unchanged reviewed source cannot alter the real import path.
    sys_view=types.SimpleNamespace(path=list(sys.path),stdin=sys.stdin,stdout=sys.stdout,stderr=sys.stderr)
    allowed_stdlib={"json","re","collections","fractions","hashlib","itertools","pathlib"}
    def fixed_import(name,globals=None,locals=None,fromlist=(),level=0):
        if level!=0:raise ImportError("unreviewed relative dependency")
        if name=="sys":return sys_view
        if name in local:return local[name]
        if name in allowed_stdlib:return builtins.__import__(name,globals,locals,fromlist,level)
        raise ImportError("unreviewed dependency")
    fixed_builtins=dict(vars(builtins),__import__=fixed_import)
    for module,(path,source) in zip((survey,bounds,coupled),sources):
        module.__file__=str(path);module.__dict__["__builtins__"]=fixed_builtins
        exec(compile(source,str(path),"exec",dont_inherit=True),module.__dict__)
    return survey,bounds,coupled
try:survey_flow,eligibility_bounds,coupled_bounds=_reviewed()
except (ValueError,ImportError):
    if __name__=="__main__":
        print('{"error":{"code":"DEPENDENCY_MISMATCH","message":"Exact reviewed L10 dependency closure required."}}',file=sys.stderr);raise SystemExit(2)
    raise

MAX_BYTES=1_048_576
MAX_OUTPUT=1_048_576
MAX_CONSTRAINTS=8
MAX_RATIONAL=1_000_000_000
RATIONAL=re.compile(r"-?(?:0|[1-9][0-9]{0,9})(?:/[1-9][0-9]{0,9})?\Z")
TARGETS={"before_rate","after_rate","change"}
OPS={"<","<=","==",">=",">"}

def _check(c):
    if not c:raise ValueError("invalid joint feasibility request")
def _canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def _fraction(v):return None if v is None else dict(numerator=v.numerator,denominator=v.denominator)
def _parse(v):
    _check(type(v) is str and RATIONAL.fullmatch(v) is not None)
    n,_,d=v.partition("/");n=int(n);d=int(d) if d else 1
    _check(abs(n)<=MAX_RATIONAL and 1<=d<=MAX_RATIONAL)
    return Fraction(n,d)
def _compare(a,op,b):
    if op=="<":return a<b
    if op=="<=":return a<=b
    if op=="==":return a==b
    if op==">=":return a>=b
    if op==">":return a>b
    raise RuntimeError("validated comparator invariant")

def audit(req):
    _check(type(req) is dict and req.keys()=={"coupled_request","metric","constraints"})
    metric=req["metric"];_check(type(metric) is str and metric in coupled_bounds.METRICS)
    raw_constraints=req["constraints"]
    _check(type(raw_constraints) is list and 1<=len(raw_constraints)<=MAX_CONSTRAINTS)
    constraints=[]
    for c in raw_constraints:
        _check(type(c) is dict and c.keys()=={"target","op","value"})
        t,o=c["target"],c["op"]
        _check(type(t) is str and t in TARGETS and type(o) is str and o in OPS)
        constraints.append((t,o,_parse(c["value"])))
    spec=req["coupled_request"]
    # Actual pinned V3-A validates the original request and computes all four
    # marginal joint delta bounds; check selected metric's enumerated counts/extrema.
    original=coupled_bounds.audit(spec)
    rows=[{r["id"]:r for r in w["records"]} for w in spec["waves"]]
    unknown=[{r["id"] for r in table.values() if r["eligibility"]=="unknown"} for table in rows]
    shared=set(spec["shared_unknown_ids"])
    variables=[(None,x) for x in sorted(shared)]
    variables += [(w,x) for w in range(2) for x in sorted(unknown[w]-shared)]
    invited_only,statuses=coupled_bounds.METRICS[metric]
    def contribution(r):
        return int(r["invited"] and r["response_status"] in statuses),int(not invited_only or r["invited"])
    bases=[]
    for table in rows:
        pairs=[contribution(r) for r in table.values() if r["eligibility"]=="eligible"]
        bases.append((sum(n for n,d in pairs),sum(d for n,d in pairs)))
    effects=[tuple(contribution(rows[i][x]) if w in (None,i) else (0,0) for i in range(2)) for w,x in variables]
    found=0;defined=0;undefined=0;before_undefined=0;after_undefined=0;both_undefined=0
    per=[0]*len(constraints);individual=[None]*len(constraints)
    joint=None;undef_witness=None;lo=hi=None
    for bits in product((False,True),repeat=len(variables)):
        n,d=bases[0];nn,dd=bases[1]
        for take,pair in zip(bits,effects):
            if take:
                n+=pair[0][0];d+=pair[0][1];nn+=pair[1][0];dd+=pair[1][1]
        if not (0<=n<=d and 0<=nn<=dd):raise RuntimeError("count invariant")
        def witness():
            maps=[{},{}]
            for (w,x),bit in zip(variables,bits):
                for i in range(2):
                    if w in (None,i):maps[i][x]=bit
            a=Fraction(n,d) if d else None;b=Fraction(nn,dd) if dd else None
            return dict(unknown_assignments=maps,before=dict(numerator=n,denominator=d),after=dict(numerator=nn,denominator=dd),
                        before_rate=_fraction(a),after_rate=_fraction(b),change=_fraction(b-a if a is not None and b is not None else None))
        before_undefined+=not d;after_undefined+=not dd;both_undefined+=not d and not dd
        if not d or not dd:
            undefined+=1
            if undef_witness is None:undef_witness=witness()
            continue
        defined+=1
        a=Fraction(n,d);b=Fraction(nn,dd);delta=b-a
        values={"before_rate":a,"after_rate":b,"change":delta}
        lo=delta if lo is None or delta<lo else lo;hi=delta if hi is None or delta>hi else hi
        matches=[_compare(values[t],o,v) for t,o,v in constraints]
        for i,yes in enumerate(matches):
            if yes:
                per[i]+=1
                if individual[i] is None:individual[i]=witness()
        if all(matches):
            found+=1
            if joint is None:joint=witness()
    ref=original["metrics"][metric]
    if (defined+undefined!=original["assignment_count"] or defined!=ref["defined_assignment_count"] or
            undefined!=ref["undefined_assignment_count"] or before_undefined!=ref["before_undefined_assignment_count"] or
            after_undefined!=ref["after_undefined_assignment_count"] or both_undefined!=ref["both_undefined_assignment_count"] or
            _fraction(lo)!=ref["minimum_delta"] or _fraction(hi)!=ref["maximum_delta"]):
        raise RuntimeError("reviewed A count/extrema mismatch")
    return dict(schema="pocket.lattice.l10.joint_feasibility.v1",
        scope="supplied synthetic explicitly coupled assignments only; both denominators must be positive",
        metric=metric,conditional_on_both_positive_denominators=True,
        assignment_count=original["assignment_count"],both_defined_assignment_count=defined,
        undefined_assignment_count=undefined,before_undefined_assignment_count=before_undefined,
        after_undefined_assignment_count=after_undefined,both_undefined_assignment_count=both_undefined,
        satisfying_assignment_count=found,defined_nonsatisfying_assignment_count=defined-found,
        classification="feasible" if found else "infeasible" if defined else "undefined_only",
        each_constraint_individually_attainable_jointly_impossible=bool(defined and not found and all(per)),
        satisfying_witness=joint,undefined_witness=undef_witness,
        constraint_results=[dict(target=t,op=o,value=_fraction(v),satisfying_assignment_count=per[i],witness=individual[i])
                            for i,(t,o,v) in enumerate(constraints)],
        coupled_request_sha256=original["canonical_request_sha256"],
        reviewed_a_receipt_sha256=hashlib.sha256(_canon(original)).hexdigest(),
        reviewed_a_defined_counts_and_delta_extrema_match=True,
        eligibility_inferred=False,population_rate_estimated=False,automatic_decision_performed=False,
        source_completeness_verified=False)

def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_BYTES)
    return audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=coupled_bounds._object,
                            parse_int=coupled_bounds._number,parse_float=coupled_bounds._number,parse_constant=coupled_bounds._number))
def main():
    try:
        out=_canon(run(sys.stdin.buffer.read(MAX_BYTES+1)));_check(len(out)<=MAX_OUTPUT)
    except (ValueError,TypeError,RecursionError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a bounded synthetic coupled joint feasibility request."}}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out+b"\n");return 0
if __name__=="__main__":raise SystemExit(main())
