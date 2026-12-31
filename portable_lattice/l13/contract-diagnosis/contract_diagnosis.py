"""Fixed synthetic scalar contract same-row named issue diagnosis."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType
import unicodedata

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l13/contract-check/contract_check.py",10471,"a5f3ddb6e48e304dd810768224b2ae63f2fd4e50c59919be000bc12481683398"),
    ("portable_lattice/l01/schema_drift.py",6188,"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9"),
    ("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
    ("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
)
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded supplied JSONL, exact contract receipt and named issue rules."}}\n'
MAX_WIRE=4*1024*1024
MAX_OUTPUT=4*1024*1024
MAX_RULES=8
WITNESS_CAP=64
KINDS=("boolean","integer","real","string")
REASONS=("missing_required","null_disallowed","type_disallowed","unknown_field")
def rawsha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8","strict")
def sha(v):return rawsha(canon(v))
def require(ok):
    if not ok:raise ValueError("invalid_contract_diagnosis")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def _read_pins():
    checked=[]
    try:
        for relative,size,pin in PINS:
            p=ROOT/relative
            if p.is_symlink():raise ValueError("pinned_dependency_mismatch")
            with p.open("rb") as f:raw=f.read(size+1)
            require(len(raw)==size and rawsha(raw)==pin)
            checked.append((p,raw))
    except OSError:raise ValueError("pinned_dependency_mismatch") from None
    return checked
def _load():
    # Preflight full exact literal closure before A activation. Its own
    # reviewed loader consumes exact hashes before activating its three
    # dependencies; no unverified source or arbitrary dispatch.
    p,raw=_read_pins()[0]
    m=ModuleType("_lattice_l13_v3_c_reviewed_contract")
    m.__file__=str(p)
    exec(compile(raw,str(p),"exec",dont_inherit=True),m.__dict__)
    return m
try:A=_load()
except (ValueError,OSError,ImportError,SyntaxError):
    sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def _label(s):
    require(type(s) is str and bool(s.strip()) and len(s.encode("utf-8","strict"))<=128)
    require(not any(unicodedata.category(ch) in ("Cc","Cf","Cs","Zl","Zp") for ch in s))
    return s
def _rules(raw,decl,unknown):
    require(type(raw) is list and 1<=len(raw)<=MAX_RULES)
    names=set();predicates=set();out=[]
    for rule in raw:
        exact(rule,("name","field","reason","observed_kind"))
        name,field=_label(rule["name"]),_label(rule["field"])
        reason,kind=rule["reason"],rule["observed_kind"]
        require(type(reason) is str and reason in REASONS and type(kind) is str)
        d=decl.get(field)
        if reason=="unknown_field":require(d is None and unknown=="reject" and kind in ("null",*KINDS))
        elif reason=="missing_required":require(d is not None and d["required"] and kind=="absent")
        elif reason=="null_disallowed":require(d is not None and not d["nullable"] and kind=="null")
        else:require(d is not None and kind in KINDS and kind not in d["types"])
        predicate=(field,reason,kind)
        require(name not in names and predicate not in predicates)
        names.add(name);predicates.add(predicate);out.append(dict(rule))
    return sorted(out,key=lambda r:r["name"])
def _kind(v):return {type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string"}[type(v)]
def _issues(row,decl,unknown):
    # Independent complete named triple occurrence reconstruction, not A's
    # truncated witness list. Each field has at most one issue on a row.
    out=set()
    for name,d in decl.items():
        if name not in row:
            if d["required"]:out.add((name,"missing_required","absent"))
        elif row[name] is None:
            if not d["nullable"]:out.add((name,"null_disallowed","null"))
        elif _kind(row[name]) not in d["types"]:out.add((name,"type_disallowed",_kind(row[name])))
    if unknown=="reject":
        out.update((n,"unknown_field",_kind(row[n])) for n in row.keys()-decl.keys())
    return out
def _marginal_triples(report,decl,unknown):
    """Derive complete triple totals independently from A's field profiles."""
    triples=Counter();field_reasons=Counter()
    for field in report["violation_table"]:
        n=field["field"];d=decl.get(n);require(field["declared"]==(d is not None))
        expected=Counter()
        if d is None:
            if unknown=="reject":
                expected["unknown_field","null"]=field["null"]
                expected.update({("unknown_field",kind):v for kind,v in field["types"].items()})
        else:
            if d["required"]:expected["missing_required","absent"]=field["absent"]
            if not d["nullable"]:expected["null_disallowed","null"]=field["null"]
            expected.update({("type_disallowed",kind):v for kind,v in field["types"].items() if kind not in d["types"]})
        byreason=Counter()
        for (reason,kind),count in expected.items():
            if count:
                triples[n,reason,kind]=count;byreason[reason]+=count
        require({k:byreason[k] for k in REASONS}==field["violations"])
        field_reasons.update({(n,k):v for k,v in field["violations"].items() if v})
    return triples,field_reasons

def audit(req):
    _read_pins()
    exact(req,("source_base64","source_sha256","accepted_sha256","contract","receipt_sha256","rules"))
    require(len(canon(req))<=MAX_WIRE and A.is_digest(req["receipt_sha256"]))
    common={k:req[k] for k in ("source_base64","source_sha256","accepted_sha256","contract")}
    decl,unknown=A._contracts(req["contract"])
    rules=_rules(req["rules"],decl,unknown)
    # Actual A receipt validation includes all producer domains and source
    # digests, including L01/L06 accepted-row profiles. No external report.
    report=A.audit(common)
    require(sha(report)==req["receipt_sha256"])
    raw=A._b64(req["source_base64"])
    q=A.l16.quarantine(raw);accepted=q["accepted"];rejected=q["rejected"]
    require(q["input_sha256"]==rawsha(raw)==req["source_sha256"]==report["source_sha256"])
    require(sha(accepted)==req["accepted_sha256"]==report["accepted_sha256"])
    counts=report["counts"];lines=q["counts"]["lines"];n=len(accepted)
    require(lines==n+len(rejected)==counts["lines"] and n==q["counts"]["accepted"]==counts["accepted_rows"])
    require(len(rejected)==q["counts"]["rejected"]==counts["rejected_lines"])
    require(sorted(a["line"] for a in accepted+rejected)==list(range(1,lines+1)))
    require(report["quarantine_reasons"]==dict(sorted(Counter(x["reason"] for x in rejected).items())))
    require(report["quarantine_witnesses"]==rejected[:WITNESS_CAP] and report["quarantine_witnesses_omitted"]==max(0,len(rejected)-WITNESS_CAP))
    predicates=[(r["field"],r["reason"],r["observed_kind"]) for r in rules]
    bits={p:1<<i for i,p in enumerate(predicates)}
    combos=1<<len(rules);maskcounts=Counter();residual_occ=Counter();first={};triples=Counter()
    valid=total=0;witnesses=[]
    for row in accepted:
        issues=_issues(row["record"],decl,unknown);valid+=not issues;total+=len(issues);triples.update(issues)
        for field,reason,kind in sorted(issues):
            if len(witnesses)<WITNESS_CAP:witnesses.append(dict(line=row["line"],line_sha256=row["sha256"],field=field,reason=reason,observed_kind=kind))
        mask=sum(bits[p] for p in issues if p in bits)
        other=len(issues-bits.keys())
        key=(mask,bool(other));maskcounts[key]+=1;residual_occ[key]+=other
        first.setdefault(key,dict(line=row["line"],line_sha256=row["sha256"]))
    expected,field_reasons=_marginal_triples(report,decl,unknown)
    actual_reasons=Counter()
    for (field,reason,kind),count in triples.items():actual_reasons[field,reason]+=count
    require(triples==expected and actual_reasons==field_reasons and sum(triples.values())==total==counts["violations"])
    require(valid==counts["valid_accepted_rows"] and n-valid==counts["invalid_accepted_rows"])
    require(witnesses==report["violation_witnesses"] and report["violation_witnesses_omitted"]==max(0,total-WITNESS_CAP))
    require(report["accepted_rows_conform"]==(not (n-valid) if n else None))
    require(report["supplied_source_conforms"]==(False if rejected or n-valid else True if n else None))
    def matched(mask):
        return [r["name"] for i,r in enumerate(rules) if mask&(1<<i)]
    classes=[]
    for mask in range(combos):
        for residual in (False,True):
            key=(mask,residual);cnt=maskcounts[key]
            require(bool(cnt)==(key in first) and bool(residual_occ[key])==(bool(cnt) and residual))
            classes.append(dict(mask=mask,matched_rules=matched(mask),has_other_violations=residual,accepted_rows=cnt,
                named_violation_occurrences=cnt*len(matched(mask)),other_violation_occurrences=residual_occ[key],first_witness=first.get(key)))
    require(sum(x["accepted_rows"] for x in classes)==n and maskcounts[0,False]==valid)
    named=sum(x["named_violation_occurrences"] for x in classes);other=sum(x["other_violation_occurrences"] for x in classes)
    require(named+other==total and named==sum(triples[p] for p in predicates))
    subsets=[]
    for subset in range(1,combos):
        # Inclusive support asks only whether every named rule in subset
        # occurs on the same accepted row; other matching rules not excluded.
        no_other=sum(maskcounts[m,False] for m in range(combos) if m&subset==subset)
        with_other=sum(maskcounts[m,True] for m in range(combos) if m&subset==subset)
        subsets.append(dict(subset_mask=subset,rules=matched(subset),accepted_rows_containing_subset=no_other+with_other,with_other_violations=with_other,without_other_violations=no_other))
    margins=[]
    for i,r in enumerate(rules):
        bit=1<<i;match=subsets[bit-1];cnt=match["accepted_rows_containing_subset"]
        sole=maskcounts[bit,False]+maskcounts[bit,True]
        require(cnt==triples[predicates[i]] and sole<=cnt)
        margins.append(dict(name=r["name"],matched_rows=cnt,sole_named_rule_rows=sole,sole_actual_issue_rows=maskcounts[bit,False],
            overlapping_named_rule_rows=cnt-sole,also_other_violation_rows=match["with_other_violations"]))
    result=dict(schema="pocket.lattice.l13.contract_diagnosis.v1",
        scope="Same supplied accepted physical rows and exact named violation triples; not causal diagnosis, repair, migration or source truth.",
        input_sha256=sha(req),source_sha256=q["input_sha256"],accepted_sha256=sha(accepted),contract_sha256=report["contract_sha256"],receipt_sha256=sha(report),
        rule_order=rules,rules_sha256=sha(rules),counts=counts,accepted_rows_conform=report["accepted_rows_conform"],
        supplied_source_conforms=report["supplied_source_conforms"],named_violation_occurrences=named,other_violation_occurrences=other,
        exact_classes=classes,subset_support=subsets,rule_margins=margins,quarantine_reasons=report["quarantine_reasons"],
        quarantine_witnesses=report["quarantine_witnesses"],quarantine_witnesses_omitted=report["quarantine_witnesses_omitted"],
        raw_payload_disclosed=False,repair_performed=False,source_truth_verified=False)
    require(len(canon(result))<=MAX_OUTPUT)
    return result

def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_WIRE+1);require(len(raw)<=MAX_WIRE)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=A.l01._object,
                       parse_int=A.l01._integer,parse_float=A.l01._real,parse_constant=A.l01._constant)
        sys.stdout.buffer.write(canon(audit(req))+b"\n");return 0
    except (ValueError,UnicodeError,TypeError,KeyError,OverflowError,RecursionError,OSError):
        sys.stderr.buffer.write(ERROR);return 2
if __name__=="__main__":raise SystemExit(main())
