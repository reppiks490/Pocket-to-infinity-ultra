"""Exact explicit partition of supplied survey/analytic arrays and anonymous claim rollup."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
O="portable_lattice/l10/disposition-report-reconciliation/disposition_report.py"
PINS=((O,13618,"2f144b2a380e21aa77afd236871381bd5522f8f58d70371caaef6710902ca71c"),
("portable_lattice/l10/response-field-availability/response_availability.py",9585,"f8c92e3417e65e383b4dc79022b8f56915b5b581f6d1dd870284a2a8c9231ffd"),
("portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"),
("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"))
DS=("not_invited","invited_none","partial","complete","excluded")
AS=("all_observed","absent_only","null_only","absent_and_null")
ES=("eligible","ineligible","unknown")
LIMIT=5*(3*1048576+4096)+32768
class PinError(ValueError):pass
def need(x):
    if not x:raise ValueError("INVALID_PARTITION_ROLLUP")
def exact(x,ks):need(type(x) is dict and set(x)==set(ks))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(xs):
    d={}
    for k,v in xs:need(k not in d);d[k]=v
    return d
def integer(s):need(len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def real(s):need(len(s)<=620);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError("INVALID_NUMBER")
def parse(b):return json.loads(b.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=bad)
def pins():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.parent.is_symlink():raise PinError()
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        held.append((rel,b))
    return held
def actual(root,q,d):
    need(type(d) is str and re.fullmatch("[0-9a-f]{64}",d) is not None)
    b=canon(q);need(len(b)<=3*1048576+4096)
    p=subprocess.run([sys.executable,"-I","-B",str(root/O)],input=b,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},capture_output=True,timeout=120)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=65536 and sha(p.stdout)==d)
    a=parse(p.stdout);need(canon(a)+b"\n"==p.stdout and a["input_sha256"]==sha(b) and a["schema"]=="pocket.lattice.l10.disposition_report_reconciliation.v1")
    need(all(a[k] is False for k in ("raw_ids_disclosed","raw_fields_disclosed","raw_reasons_disclosed","identity_inferred","actual_eligibility_inferred","population_inference_verified","report_modified","selection_performed")))
    return a
def frac(n,d):return dict(numerator=n,denominator=d,ratio=str(Fraction(n,d)) if d else None)
def matrix():return {d:{s:0 for s in AS} for d in DS}
def total(m):return sum(sum(row.values()) for row in m.values())
def addmat(ms):return {d:{s:sum(m[d][s] for m in ms) for s in AS} for d in DS}
def model(q):
    a=q["availability_request"];r=a["survey"]["request"]["records"];x=a["analysis"]["request"]["rows"];c=a["analysis"]["request"]["columns"]
    p={z["survey"]:z["analysis"] for z in a["ordinal_pairs"]}
    need(len(r)==len(x)==len(p)<=256 and set(p)==set(p.values())==set(range(len(r))))
    return r,x,c,p
def scope(q):
    r=q["report"];return r["eligibilities"],r["domain"],[m["metric"] for m in r["metric_claims"]]
def oracle(q):
    rs,rows,cols,p=model(q);els,domain,names=scope(q)
    cube={e:matrix() for e in ES};inside={e:matrix() for e in ES};oe=matrix();od=matrix()
    selected=[]
    for i,r in enumerate(rs):
        row=rows[p[i]];absent=any(c not in row for c in cols);null=any(c in row and row[c] is None for c in cols)
        state=AS[3 if absent and null else 1 if absent else 2 if null else 0]
        e=r["eligibility"];d=DS[0] if not r["invited"] else DS[1] if r["response_status"]=="none" else r["response_status"]
        cube[e][d][state]+=1
        if e not in els:oe[d][state]+=1
        elif domain=="invited_only" and not r["invited"]:od[d][state]+=1
        else:inside[e][d][state]+=1;selected.append((r,state))
    a=addmat(list(inside.values()))
    iv=[(r,s) for r,s in selected if r["invited"]];co=[(r,s) for r,s in selected if r["response_status"]=="complete"];nr=[(r,s) for r,s in selected if r["response_status"] in ("partial","complete")]
    ms=dict(invited_over_domain=frac(len(iv),len(selected)),complete_over_domain=frac(len(co),len(selected)),nonexcluded_recorded_over_invited=frac(len(nr),len(iv)),complete_all_observed_over_complete=frac(sum(s==AS[0] for r,s in co),len(co)),nonexcluded_recorded_all_observed_over_nonexcluded_recorded=frac(sum(s==AS[0] for r,s in nr),len(nr)),excluded_over_invited=frac(sum(r["response_status"]=="excluded" for r,s in iv),len(iv)))
    ledgers={e:dict(all_supplied_count=total(cube[e]),included_count=total(inside[e]),outside_count=total(cube[e])-total(inside[e]),all_supplied_disposition_matrix=cube[e],included_disposition_matrix=inside[e]) for e in ES}
    need(total(a)+total(oe)+total(od)==len(rs))
    return dict(total_supplied_records=len(rs),actual_domain_count=total(a),actual_disposition_matrix=a,outside_eligibility=dict(count=total(oe),matrix=oe),outside_invitation_domain=dict(count=total(od),matrix=od),static_eligibility_ledgers=ledgers),[ms[k] for k in names]
def addtree(xs):
    v=xs[0]
    if type(v) is dict:return {k:addtree([x[k] for x in xs]) for k in v}
    need(type(v) is int and all(type(x) is int for x in xs));return sum(xs)
def errors(actuals,claims):
    ds=[c-a for a,c in zip(actuals,claims)]
    return dict(signed_sum=sum(ds),absolute_sum=sum(abs(d) for d in ds))
def audit(q):
    exact(q,("parent","cohorts"));parent=q["parent"];exact(parent,("request","stdout_sha256"));cohorts=q["cohorts"];need(type(cohorts) is list and 2<=len(cohorts)<=4)
    held=pins()
    with tempfile.TemporaryDirectory(prefix="l10-partition-rollup-") as td:
        root=Path(td)
        for rel,b in held:
            f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
        par=actual(root,parent["request"],parent["stdout_sha256"])
        reports=[]
        for c in cohorts:
            exact(c,("request","stdout_sha256","survey_ordinals","analysis_ordinals"))
            reports.append(actual(root,c["request"],c["stdout_sha256"]))
    pq=parent["request"];prs,px,pc,pp=model(pq);seen_s=set();seen_a=set()
    for c in cohorts:
        rs,x,cols,p=model(c["request"]);sm=c["survey_ordinals"];am=c["analysis_ordinals"]
        need(scope(c["request"])==scope(pq) and canon(cols)==canon(pc))
        for m,rows,source,seen in ((sm,rs,prs,seen_s),(am,x,px,seen_a)):
            need(type(m) is list and len(m)==len(rows))
            for i,j in enumerate(m):
                need(type(j) is int and 0<=j<len(source) and j not in seen and canon(rows[i])==canon(source[j]));seen.add(j)
        need(all(am[p[i]]==pp[sm[i]] for i in p))
    need(seen_s==set(range(len(prs))) and seen_a==set(range(len(px))))
    ledgers=[];metrics=[]
    for x,a in zip([pq]+[c["request"] for c in cohorts],[par]+reports):
        l,m=oracle(x);need(all(canon(a[k])==canon(v) for k,v in l.items()) and canon([z["actual"] for z in a["metric_results"]])==canon(m));ledgers.append(l);metrics.append(m)
    rolled=addtree(ledgers[1:]);need(rolled==ledgers[0])
    claim_matrix=addmat([r["claimed_disposition_matrix"] for r in reports]);claim_count=sum(r["claimed_domain_count"] for r in reports)
    matrix_matches=claim_matrix==par["claimed_disposition_matrix"];count_matches=claim_count==par["claimed_domain_count"]
    me={d:{s:errors([r["actual_disposition_matrix"][d][s] for r in reports],[r["claimed_disposition_matrix"][d][s] for r in reports]) for s in AS} for d in DS}
    result=[]
    for j,p in enumerate(par["metric_results"]):
        rs=[r["metric_results"][j] for r in reports];a=[r["actual"] for r in rs];c=[r["claimed"] for r in rs]
        n=sum(z["numerator"] for z in a);d=sum(z["denominator"] for z in a);need(frac(n,d)==p["actual"])
        cn=sum(z["numerator"] for z in c);cd=sum(z["denominator"] for z in c)
        coherent=all(r["claim_arithmetic_matches"] for r in rs);pooled=frac(cn,cd) if coherent else None
        match=coherent and p["claim_arithmetic_matches"] and pooled==p["claimed"]
        result.append(dict(metric=p["metric"],actual_pooled=p["actual"],cohort_actual=a,cohort_claimed=c,parent_claim=p["claimed"],cohort_claim_raw_sum=dict(numerator=cn,denominator=cd),pooled_cohort_claim=pooled,cohort_claim_arithmetic_coherent=coherent,rollup_matches_parent_claim=match,numerator_error=errors([z["numerator"] for z in a],[z["numerator"] for z in c]),denominator_error=errors([z["denominator"] for z in a],[z["denominator"] for z in c])))
    return dict(schema="pocket.lattice.l10.disposition_partition_rollup.v1",input_sha256=sha(canon(q)),parent_stdout_sha256=parent["stdout_sha256"],cohort_stdout_sha256=[c["stdout_sha256"] for c in cohorts],cohort_count=len(cohorts),exact_disjoint_dual_ordinal_coverage=True,exact_typed_commuting_projection=True,actual_rollup=rolled,cohort_actual_ledgers=ledgers[1:],parent_report_matches=par["disposition"]=="matched",all_cohort_reports_match=all(r["disposition"]=="matched" for r in reports),cohort_report_matches=[r["disposition"]=="matched" for r in reports],claimed_domain_rollup=claim_count,parent_claimed_domain_count=par["claimed_domain_count"],claimed_matrix_rollup=claim_matrix,parent_claimed_matrix=par["claimed_disposition_matrix"],claimed_domain_matches_parent=count_matches,claimed_matrix_matches_parent=matrix_matches,claim_rollup_matches_parent=count_matches and matrix_matches and all(r["rollup_matches_parent_claim"] for r in result),domain_count_error=errors([r["actual_domain_count"] for r in reports],[r["claimed_domain_count"] for r in reports]),matrix_errors=me,metric_rollup=result,raw_rows_disclosed=False,raw_ordinals_disclosed=False,identity_inferred=False,actual_eligibility_inferred=False,population_inference_verified=False,selection_performed=False,report_modified=False)
def main():
    try:
        need(len(sys.argv)==1);b=sys.stdin.buffer.read(LIMIT+1);need(len(b)<=LIMIT);q=parse(b);need(len(canon(q))<=LIMIT)
        out=canon(audit(q))+b"\n";need(len(out)<=1048576);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_PARTITION_ROLLUP"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
