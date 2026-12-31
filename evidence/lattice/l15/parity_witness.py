"""L15-B: independent synthetic analytic parity witness for exact L01/L15 pins."""
import hashlib
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
PINS={
    "portable_lattice/l01/schema_drift.py":"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9",
    "portable_lattice/l15/nested_shape.py":"04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d",
}
ORIGIN="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
SEED=0x4C313542
GENERATED=256
TYPE_NAMES={type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string"}


def stable(obj):
    return json.dumps(obj,ensure_ascii=True,allow_nan=False,sort_keys=True,
                      separators=(",",":")).encode("ascii")


def digest(obj):
    return hashlib.sha256(stable(obj)).hexdigest()


def verify_pins():
    for file,sha in PINS.items():
        path=ROOT/file
        if not path.is_file() or path.resolve()!=path or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            raise RuntimeError("source pin mismatch")
    return dict(PINS)


def _require(ok,label):
    if not ok:
        raise AssertionError(label)


def _counts(rows,key):
    # Independently enumerate every field occurrence rather than using either
    # module's scanning/profile helpers. Python exact class mapping avoids bool/int equality.
    categories=Counter(TYPE_NAMES[type(r[key])] for r in rows if key in r)
    present=sum(categories.values())
    return present,len(rows)-present,dict(categories)


def _rate(before_n,before_total,after_n,after_total,empty):
    # Fraction arithmetic is independent of the tools' integer cross-products.
    if not before_total or not after_total:
        return empty
    x,y=Fraction(before_n,before_total),Fraction(after_n,after_total)
    if x<y:return "increased"
    if x>y:return "decreased"
    return "unchanged"


def _presence(left,right,comparable,empty):
    if not comparable:return empty
    if not left:return "introduced"
    if not right:return "removed"
    return "observed_on_both_sides"


def _diff(before_types,after_types,comparable):
    if not comparable:return [],[]
    return sorted(set(after_types)-set(before_types)),sorted(set(before_types)-set(after_types))


def expected_reports(before,after):
    """Construct independent expected full outputs on the flat-record overlap."""
    bn,an=len(before),len(after)
    comparable=bool(bn and an)
    fields=sorted(set().union(*(set(r) for r in before+after)))
    l01_fields=[]
    l15_fields=[]
    for key in fields:
        bp,ba,bt=_counts(before,key)
        ap,aa,at=_counts(after,key)
        bz,az=bt.get("null",0),at.get("null",0)
        b_nonnull={k:v for k,v in bt.items() if k!="null"}
        a_nonnull={k:v for k,v in at.items() if k!="null"}
        added,removed=_diff(b_nonnull,a_nonnull,comparable)
        l01_fields.append({"field":key,
            "before":{"present":bp,"absent":ba,"null":bz,"types":b_nonnull,"required_observed":bp==bn if bn else None},
            "after":{"present":ap,"absent":aa,"null":az,"types":a_nonnull,"required_observed":ap==an if an else None},
            "presence_change":_presence(bp,ap,comparable,"uncomparable_empty_snapshot"),
            "types_added":added,"types_removed":removed,
            "absent_rate_change":_rate(ba,bn,aa,an,"uncomparable_empty_snapshot"),
            "null_rate_change":_rate(bz,bn,az,an,"uncomparable_empty_snapshot")})
        added,removed=_diff(bt,at,comparable)
        l15_fields.append({"path":[{"key":key}],
            "before":{"present":bp,"absent":ba,"types":bt,"empty_objects":0,"empty_arrays":0},
            "after":{"present":ap,"absent":aa,"types":at,"empty_objects":0,"empty_arrays":0},
            "presence_change":_presence(bp,ap,comparable,"uncomparable_empty_dataset"),
            "types_added":added,"types_removed":removed,
            "absent_rate_change":_rate(ba,bn,aa,an,"uncomparable_empty_dataset"),
            "null_rate_change":_rate(bz,bn,az,an,"uncomparable_empty_dataset")})
    root={"path":[],
          "before":{"present":bn,"absent":0,"types":{"object":bn} if bn else {},
                    "empty_objects":sum(not r for r in before),"empty_arrays":0},
          "after":{"present":an,"absent":0,"types":{"object":an} if an else {},
                   "empty_objects":sum(not r for r in after),"empty_arrays":0},
          "presence_change":_presence(bn,an,comparable,"uncomparable_empty_dataset"),
          "types_added":[],"types_removed":[],
          "absent_rate_change":_rate(0,bn,0,an,"uncomparable_empty_dataset"),
          "null_rate_change":_rate(0,bn,0,an,"uncomparable_empty_dataset")}
    e1={"schema":"pocket.lattice.l01.observed_schema_drift.v1","observation_only":True,
        "rows_before":bn,"rows_after":an,"comparison_available":comparable,"fields":l01_fields}
    e15={"schema":"pocket.lattice.l15.nested_json_shape.v1","observation_only":True,
         "mode":"documents","documents_before":bn,"documents_after":an,
         "nodes_before":sum(1+len(r) for r in before),"nodes_after":sum(1+len(r) for r in after),
         "comparison_available":comparable,"paths":[root,*l15_fields]}
    return e1,e15


def _normalized(label):
    if label in ("uncomparable_empty_dataset","uncomparable_empty_snapshot"):
        return "unavailable"
    return label


def compare_case(name,before,after):
    verify_pins()
    from portable_lattice.l01.schema_drift import compare as l01
    from portable_lattice.l15.nested_shape import compare as l15
    e1,e15=expected_reports(before,after)
    r1,r15=l01(before,after),l15(before,after,"documents")
    _require(stable(r1)==stable(e1),"L01 analytic oracle discrepancy")
    _require(stable(r15)==stable(e15),"L15 analytic oracle discrepancy")
    # Direct parity projection in addition to both independent full-report oracles.
    _require(r15["paths"][0]["path"]==[],"missing L15 explicit root")
    p15={p["path"][0]["key"]:p for p in r15["paths"][1:]}
    _require(set(p15)=={p["field"] for p in r1["fields"]},"field/path identity mismatch")
    for first in r1["fields"]:
        second=p15[first["field"]]
        for side in ("before","after"):
            a,b=first[side],second[side]
            _require((a["present"],a["absent"],a["null"],a["types"])==
                     (b["present"],b["absent"],b["types"].get("null",0),
                      {k:v for k,v in b["types"].items() if k!="null"}),"count parity mismatch")
        for change in ("presence_change","absent_rate_change","null_rate_change"):
            _require(_normalized(first[change])==_normalized(second[change]),"direction parity mismatch")
        for change in ("types_added","types_removed"):
            _require(first[change]==[x for x in second[change] if x!="null"],"nonnull type parity mismatch")
    return {"case":name,"rows_before":len(before),"rows_after":len(after),
            "field_count":len(r1["fields"]),"comparison_available":r1["comparison_available"],
            "input_sha256":digest({"before":before,"after":after}),
            "l01_output_sha256":digest(r1),"l15_output_sha256":digest(r15),"parity_verified":True}


def fixed_cases():
    return [
        ("literal_keys",
         [{"a.b":True,"a/b":0,"":None,"0":""},{"a.b":1,"01":False,"é":None},
          {"a.b":1.0,"e\u0301":0.0,"null":""},{"a.b":None,"a/b":False}],
         [{"a.b":None,"a/b":0,"":False,"0":1},{"a.b":False,"01":None,"new":""}]),
        ("unequal_ratios",[{"x":None},{}],[{"x":None},{},{"x":1},{}]),
        ("empty_both",[],[]),
        ("empty_before",[],[{"x":None},{}]),
        ("empty_after",[{"x":None},{}],[]),
        ("empty_documents",[{},{}],[{}]),
        ("maximum_flat_fields",[{str(i):None for i in range(128)}],[{str(i):False for i in range(128)}]),
        ("maximum_common_rows",[{"x":None} if i%2 else {} for i in range(1000)],
                               [{"x":0} if i%3 else {} for i in range(1000)]),
    ]


class _LCG:
    """Explicit unsigned 32-bit LCG for reproducible bounded synthetic cases."""
    def __init__(self,state):
        self.state=state
    def choose(self,n):
        self.state=(1664525*self.state+1013904223)&0xffffffff
        return (self.state>>8)%n


def generated_cases():
    rng=_LCG(SEED)
    keys=["a","a.b","a/b","","0","01","[]","é","e\u0301","x","null","space key"]
    values=[None,True,False,0,1,-1,1.0,-0.0,"","1","x","é"]
    cases=[]
    def rows(n):
        return [{k:values[rng.choose(len(values))] for k in keys if rng.choose(4)!=0} for _ in range(n)]
    for i in range(GENERATED):
        b,a=rows(rng.choose(18)),rows(rng.choose(18))
        if not b and not a:a=[{}]
        # Unique input identity without introducing a distinct schema key per case.
        (b or a)[0]["case_marker"]=str(i)
        cases.append((f"seeded_{i:03d}",b,a))
    return cases


def witness():
    pins=verify_pins()
    fixed,generated=fixed_cases(),generated_cases()
    cases=[compare_case(*case) for case in fixed+generated]
    return {"schema":"pocket.lattice.l15b.flat_shape_parity.v1",
            "scope":"flat scalar JSON records shared by L01 and L15 documents mode",
            "observation_only":True,"origin_l20_zip_sha256":ORIGIN,"source_pins":pins,
            "seed":SEED,"generator":"unsigned32_lcg_1664525_1013904223_shift8",
            "fixed_case_count":len(fixed),"generated_case_count":len(generated),
            "case_count":len(cases),"all_analytic_and_projection_checks_passed":True,
            "case_receipts_sha256":digest(cases),"cases":cases}


def main():
    try:
        r=witness()
    except (AssertionError,RuntimeError,ValueError,OSError,ImportError):
        sys.stderr.buffer.write(b'{"error":"PARITY_OR_PIN_FAILURE"}\n')
        return 2
    sys.stdout.buffer.write(stable(r)+b"\n")
    return 0


if __name__=="__main__":raise SystemExit(main())
