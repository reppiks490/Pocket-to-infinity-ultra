"""Fixed caller-declared descriptive survey disposition report reconciliation."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l10/response-field-availability/response_availability.py",9585,"f8c92e3417e65e383b4dc79022b8f56915b5b581f6d1dd870284a2a8c9231ffd"],["portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"],["portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"]]
A="portable_lattice/l10/response-field-availability/response_availability.py"
S="portable_lattice/l10/survey_flow.py"
ELIG=("eligible","ineligible","unknown");STATUS=("none","partial","complete","excluded")
STATES=("all_observed","absent_only","null_only","absent_and_null")
LIMIT=3*1048576+4096;OUTPUT=65536
class PinError(ValueError):pass
def need(v):
    if not v:raise ValueError("INVALID_DISPOSITION_REPORT")
def exact(v,keys):need(type(v) is dict and set(v)==set(keys))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(xs):
    d={}
    for k,v in xs:need(k not in d);d[k]=v
    return d
def integer(s):need(len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def real(s):need(len(s)<=620);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError("INVALID_NUMBER")
def parse(b):return json.loads(b.decode("utf-8","strict"),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.parent.is_symlink():raise PinError()
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        out.append((rel,b))
    return out
def actual(root,entry,q,d,inputcap,outcap):
    need(entry in (A,S) and type(d) is str and re.fullmatch("[0-9a-f]{64}",d) is not None)
    b=canon(q);need(len(b)<=inputcap)
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=b,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},capture_output=True,timeout=120)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=outcap and sha(p.stdout)==d)
    r=parse(p.stdout)
    if entry==A:need(canon(r)+b"\n"==p.stdout and r["input_sha256"]==sha(b))
    return r
def frac(n,d):return dict(numerator=n,denominator=d,ratio=str(Fraction(n,d)) if d else None)
def availability(row,columns):
    absent=sum(c not in row for c in columns);null=sum(c in row and row[c] is None for c in columns)
    return "absent_and_null" if absent and null else "absent_only" if absent else "null_only" if null else "all_observed"
def counts(v):return {k:v[k] for k in STATES}
def survey_oracle(records):
    groups={}
    for e in ELIG:
        rs=[x for x in records if x["eligibility"]==e];iv=[x for x in rs if x["invited"]]
        sc=collections.Counter(x["response_status"] for x in rs);ic=collections.Counter(x["response_status"] for x in iv)
        reasons=collections.Counter(x["exclusion_reason"] for x in rs if x["response_status"]=="excluded")
        groups[e]=dict(records=len(rs),invited=len(iv),not_invited=len(rs)-len(iv),response_status_counts={k:sc[k] for k in STATUS},invited_status_counts={k:ic[k] for k in STATUS},exclusion_reason_counts=dict(reasons))
    e=groups["eligible"];n=e["records"];i=e["invited"];z=e["invited_status_counts"];c=z["complete"];v=c+z["partial"]
    return dict(schema="pocket.lattice.l10.survey_flow.v1",observation_only=True,total_records=len(records),total_invited=sum(x["invited"] for x in records),total_not_invited=sum(not x["invited"] for x in records),eligibility_counts={k:g["records"] for k,g in groups.items()},response_status_counts={k:sum(x["response_status"]==k for x in records) for k in STATUS},by_eligibility=groups,exclusion_reason_counts=dict(collections.Counter(x["exclusion_reason"] for x in records if x["response_status"]=="excluded")),fractions=dict(eligible_invited=frac(i,n),eligible_complete=frac(c,n),invited_eligible_complete=frac(c,i),eligible_nonexcluded_recorded_response=frac(v,n),invited_eligible_nonexcluded_recorded_response=frac(v,i),invited_eligible_excluded=frac(z["excluded"],i)))
DISPOSITIONS=("not_invited","invited_none","partial","complete","excluded")
METRICS=("invited_over_domain","complete_over_domain","nonexcluded_recorded_over_invited","complete_all_observed_over_complete","nonexcluded_recorded_all_observed_over_nonexcluded_recorded","excluded_over_invited")
def count(v):need(type(v) is int and 0<=v<=256);return v
def claimed_ratio(v):
    if v is None:return
    need(type(v) is str and re.fullmatch(r"(0|[1-9][0-9]{0,2})(?:/[1-9][0-9]{0,2})?",v) is not None)
    f=Fraction(v);need(str(f)==v and 0<=f<=1 and f.numerator<=256 and f.denominator<=256)
def validate(r):
    exact(r,("eligibilities","domain","claimed_domain_count","claimed_disposition_matrix","metric_claims"))
    e=r["eligibilities"];need(type(e) is list and 1<=len(e)<=3 and all(type(v) is str and v in ELIG for v in e) and len(set(e))==len(e))
    need(r["domain"] in ("all_records","invited_only"));count(r["claimed_domain_count"])
    mat=r["claimed_disposition_matrix"];exact(mat,DISPOSITIONS)
    for row in mat.values():
        exact(row,STATES)
        for n in row.values():count(n)
    ms=r["metric_claims"];need(type(ms) is list and 1<=len(ms)<=6)
    seen=set()
    for m in ms:
        exact(m,("metric","numerator","denominator","ratio"));k=m["metric"];need(type(k) is str and k in METRICS and k not in seen);seen.add(k)
        count(m["numerator"]);count(m["denominator"]);claimed_ratio(m["ratio"])
def disp(r):return "not_invited" if not r["invited"] else "invited_none" if r["response_status"]=="none" else r["response_status"]
def matrix(c):return {d:{s:c[d,s] for s in STATES} for d in DISPOSITIONS}
def independent(m,ar,sr,report):
    records=m["survey"]["request"]["records"];rows=m["analysis"]["request"]["rows"];cols=m["analysis"]["request"]["columns"]
    need(len(records)==len(rows)<=256 and 1<=len(cols)<=8 and sr==survey_oracle(records))
    relation={x["survey"]:x["analysis"] for x in m["ordinal_pairs"]};need(len(relation)==len(m["ordinal_pairs"])==len(records) and set(relation)==set(relation.values())==set(range(len(records))))
    cube={e:collections.Counter() for e in ELIG};inside={e:collections.Counter() for e in ELIG};outside_e=collections.Counter();outside_d=collections.Counter()
    for i,r in enumerate(records):
        e=r["eligibility"];k=disp(r);s=availability(rows[relation[i]],cols)
        cube[e][k,s]+=1
        if e not in report["eligibilities"]:outside_e[k,s]+=1
        elif report["domain"]=="invited_only" and k=="not_invited":outside_d[k,s]+=1
        else:inside[e][k,s]+=1
    expected=[]
    for e in ELIG:
        for iv,st in ((False,"none"),*((True,k) for k in STATUS)):
            d="not_invited" if not iv else "invited_none" if st=="none" else st
            av={s:cube[e][d,s] for s in STATES}
            expected.append(dict(eligibility=e,invited=iv,response_status=st,row_count=sum(av.values()),row_availability=av))
        g=sr["by_eligibility"][e]
        need(sum(cube[e].values())==g["records"] and sum(cube[e]["not_invited",s] for s in STATES)==g["not_invited"])
        for d in DISPOSITIONS[1:]:
            need(sum(cube[e][d,s] for s in STATES)==g["invited_status_counts"]["none" if d=="invited_none" else d])
    need(ar["strata"]==expected and ar["row_count"]==len(records) and ar["selected_column_count"]==len(cols))
    filters={"eligible_all":DISPOSITIONS,"eligible_invited":DISPOSITIONS[1:],"eligible_complete":("complete",),"eligible_nonexcluded_recorded_response":("partial","complete")}
    for name,ds in filters.items():
        n=sum(cube["eligible"][d,s] for d in ds for s in STATES);o=sum(cube["eligible"][d,"all_observed"] for d in ds)
        need(ar["denominators"][name]==dict(denominator=n,fields_observed=o,fields_unobserved=n-o,ratio=frac(o,n)["ratio"]))
    total=collections.Counter();included=collections.Counter()
    for e in ELIG:total.update(cube[e]);included.update(inside[e])
    for d in DISPOSITIONS:
        for s in STATES:need(total[d,s]==included[d,s]+outside_e[d,s]+outside_d[d,s])
    need(sum(total.values())==len(records))
    return cube,inside,included,outside_e,outside_d
def metric_values(inc):
    n=sum(inc.values());inv=sum(inc[d,s] for d in DISPOSITIONS[1:] for s in STATES)
    comp=sum(inc["complete",s] for s in STATES);part=sum(inc["partial",s] for s in STATES);exc=sum(inc["excluded",s] for s in STATES);co=inc["complete","all_observed"];po=inc["partial","all_observed"]
    return dict(invited_over_domain=frac(inv,n),complete_over_domain=frac(comp,n),nonexcluded_recorded_over_invited=frac(comp+part,inv),complete_all_observed_over_complete=frac(co,comp),nonexcluded_recorded_all_observed_over_nonexcluded_recorded=frac(co+po,comp+part),excluded_over_invited=frac(exc,inv))
def audit(q):
    exact(q,("availability_request","availability_stdout_sha256","report"));r=q["report"];validate(r);m=q["availability_request"];held=pins()
    with tempfile.TemporaryDirectory(prefix="l10-disposition-report-") as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        ar=actual(root,A,m,q["availability_stdout_sha256"],2*1048576+4096,65536)
        sr=actual(root,S,m["survey"]["request"],m["survey"]["stdout_sha256"],1048576,1048576)
    need(ar["schema"]=="pocket.lattice.l10.response_field_availability.v1" and ar["survey_stdout_sha256"]==m["survey"]["stdout_sha256"] and ar["analysis_stdout_sha256"]==m["analysis"]["stdout_sha256"])
    need(all(ar[k] is True for k in ("whole_survey_verified","whole_missingness_verified","stratified_missingness_verified","explicit_bijection_verified")) and all(ar[k] is False for k in ("raw_ids_disclosed","field_names_disclosed","exclusion_reasons_disclosed","identity_inferred","population_inference_verified","actual_eligibility_inferred","selection_performed")))
    cube,inside,inc,oe,od=independent(m,ar,sr,r);actual_matrix=matrix(inc);claim=r["claimed_disposition_matrix"];n=sum(inc.values());claimed_total=sum(v for z in claim.values() for v in z.values())
    miss=[dict(disposition=d,availability=s,actual=actual_matrix[d][s],claimed=claim[d][s]) for d in DISPOSITIONS for s in STATES if actual_matrix[d][s]!=claim[d][s]]
    actual_metrics=metric_values(inc);results=[]
    for x in r["metric_claims"]:
        k=x["metric"];n0,d0=x["numerator"],x["denominator"]
        arithmetic=(n0<=d0 and x["ratio"]==frac(n0,d0)["ratio"] and (d0!=0 or n0==0))
        a=actual_metrics[k];nc=n0==a["numerator"];dc=d0==a["denominator"];rc=x["ratio"]==a["ratio"]
        results.append(dict(metric=k,claimed={z:x[z] for z in ("numerator","denominator","ratio")},actual=a,claim_arithmetic_matches=arithmetic,numerator_matches=nc,denominator_matches=dc,ratio_matches=rc,all_match=arithmetic and nc and dc and rc))
    decomp={e:dict(all_supplied_count=sum(cube[e].values()),included_count=sum(inside[e].values()),outside_count=sum(cube[e].values())-sum(inside[e].values()),all_supplied_disposition_matrix=matrix(cube[e]),included_disposition_matrix=matrix(inside[e])) for e in ELIG}
    conservation=claimed_total==r["claimed_domain_count"];denmatch=n==r["claimed_domain_count"];matched=not miss and conservation and denmatch and all(x["all_match"] for x in results)
    return dict(schema="pocket.lattice.l10.disposition_report_reconciliation.v1",input_sha256=sha(canon(q)),availability_stdout_sha256=q["availability_stdout_sha256"],survey_stdout_sha256=m["survey"]["stdout_sha256"],analysis_stdout_sha256=m["analysis"]["stdout_sha256"],scope="Exact explicit caller declared report-domain and supplied static dispositions, analytic availability, raw denominator and descriptive count arithmetic only. No population, eligibility or identity inference, report mutation or selection.",declared_eligibilities=r["eligibilities"],declared_domain=r["domain"],total_supplied_records=ar["row_count"],actual_domain_count=n,claimed_domain_count=r["claimed_domain_count"],domain_count_matches=denmatch,claimed_matrix_total=claimed_total,claimed_matrix_conserves=conservation,actual_disposition_matrix=actual_matrix,claimed_disposition_matrix=claim,matrix_mismatch_cells=miss,outside_eligibility=dict(count=sum(oe.values()),matrix=matrix(oe)),outside_invitation_domain=dict(count=sum(od.values()),matrix=matrix(od)),static_eligibility_ledgers=decomp,metric_results=results,disposition="matched" if matched else "mismatched",raw_ids_disclosed=False,raw_fields_disclosed=False,raw_reasons_disclosed=False,identity_inferred=False,actual_eligibility_inferred=False,population_inference_verified=False,report_modified=False,selection_performed=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);q=parse(raw);need(len(canon(q))<=LIMIT)
        out=canon(audit(q))+b"\n";need(len(out)<=OUTPUT);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_DISPOSITION_REPORT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
