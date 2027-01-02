"""Exact descriptive reconciliation of explicitly claimed exclusion disclosures."""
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
    if not v:raise ValueError("INVALID_EXCLUSION_DISCLOSURE")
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
def claims(c):
    exact(c,ELIG)
    for z in c.values():
        exact(z,("excluded","all_observed"));need(all(type(n) is int and 0<=n<=256 for n in z.values()) and z["all_observed"]<=z["excluded"])
def group_contract(q):
    need(q["unmapped_policy"] in ("strict","disclose"))
    a=q["reason_groups"];need(type(a) is list and 1<=len(a)<=8)
    lookup={}
    for i,g in enumerate(a):
        exact(g,("codes","claimed"));codes=g["codes"];need(type(codes) is list and 1<=len(codes)<=16)
        for code in codes:
            need(type(code) is str and re.fullmatch("[a-z][a-z0-9_]{0,63}",code) is not None and code not in lookup);lookup[code]=i
        claims(g["claimed"])
    claims(q["unmapped_claim"])
    return lookup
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
def independent(m,ar,sr,lookup):
    records=m["survey"]["request"]["records"];rows=m["analysis"]["request"]["rows"];cols=m["analysis"]["request"]["columns"];need(len(records)==len(rows)<=256 and 1<=len(cols)<=8)
    relation={p["survey"]:p["analysis"] for p in m["ordinal_pairs"]};need(len(relation)==len(m["ordinal_pairs"])==len(records) and set(relation)==set(relation.values())==set(range(len(records))))
    need(sr==survey_oracle(records))
    allstrata=collections.defaultdict(collections.Counter);byreason=collections.defaultdict(collections.Counter);mapped=collections.defaultdict(collections.Counter)
    for i,r in enumerate(records):
        e=r["eligibility"];st=r["response_status"];iv=r["invited"];a=availability(rows[relation[i]],cols)
        allstrata[e,iv,st][a]+=1
        if st=="excluded":
            reason=r["exclusion_reason"];byreason[e,reason][a]+=1;mapped[lookup.get(reason,-1),e][a]+=1
    expected=[]
    for e in ELIG:
        for iv,st in ((False,"none"),*((True,k) for k in STATUS)):
            co=allstrata[e,iv,st];expected.append(dict(eligibility=e,invited=iv,response_status=st,row_count=sum(co.values()),row_availability=counts(co)))
        reasons={reason:sum(co.values()) for (z,reason),co in byreason.items() if z==e}
        need(reasons==sr["by_eligibility"][e]["exclusion_reason_counts"])
    need(ar["strata"]==expected and ar["row_count"]==len(records) and ar["selected_column_count"]==len(cols))
    conditions={"eligible_all":lambda iv,st:True,"eligible_invited":lambda iv,st:iv,"eligible_complete":lambda iv,st:st=="complete","eligible_nonexcluded_recorded_response":lambda iv,st:st in ("complete","partial")}
    for k,f in conditions.items():
        chosen=[v for (e,iv,st),v in allstrata.items() if e=="eligible" and f(iv,st)]
        n=sum(sum(x.values()) for x in chosen);o=sum(x["all_observed"] for x in chosen)
        need(ar["denominators"][k]==dict(denominator=n,fields_observed=o,fields_unobserved=n-o,ratio=frac(o,n)["ratio"]))
    return mapped,allstrata
def report_cell(v,claim,d):
    n=sum(v.values());actual=dict(excluded=n,all_observed=v["all_observed"])
    return dict(actual=actual,claimed=claim,counts_match=actual==claim,availability=counts(v),excluded_over_invited=frac(n,d))
def audit(q):
    exact(q,("availability_request","availability_stdout_sha256","reason_groups","unmapped_policy","unmapped_claim"))
    lookup=group_contract(q);m=q["availability_request"]
    source=pins()
    with tempfile.TemporaryDirectory(prefix="l10-exclusion-disclosure-") as td:
        root=Path(td)
        for rel,b in source:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        ar=actual(root,A,m,q["availability_stdout_sha256"],2*1048576+4096,65536)
        sr=actual(root,S,m["survey"]["request"],m["survey"]["stdout_sha256"],1048576,1048576)
    need(ar["schema"]=="pocket.lattice.l10.response_field_availability.v1" and ar["survey_stdout_sha256"]==m["survey"]["stdout_sha256"] and ar["analysis_stdout_sha256"]==m["analysis"]["stdout_sha256"])
    need(all(ar[k] is True for k in ("whole_survey_verified","whole_missingness_verified","stratified_missingness_verified","explicit_bijection_verified")) and all(ar[k] is False for k in ("raw_ids_disclosed","field_names_disclosed","exclusion_reasons_disclosed","identity_inferred","population_inference_verified","actual_eligibility_inferred","selection_performed")))
    mapped,strata=independent(m,ar,sr,lookup)
    groups=[];den={}
    for e in ELIG:
        d=sr["by_eligibility"][e];n=d["invited"];x=d["invited_status_counts"]["excluded"]
        co=strata[e,True,"excluded"]
        sumco=collections.Counter()
        for g in (*range(len(q["reason_groups"])),-1):sumco.update(mapped[g,e])
        need(counts(sumco)==counts(co) and sum(co.values())==x)
        den[e]=dict(invited=n,excluded=x,excluded_all_observed=co["all_observed"],excluded_over_invited=frac(x,n))
    for i,g in enumerate(q["reason_groups"]):
        groups.append(dict(group_ordinal=i,by_eligibility={e:report_cell(mapped[i,e],g["claimed"][e],den[e]["invited"]) for e in ELIG}))
    residual={e:report_cell(mapped[-1,e],q["unmapped_claim"][e],den[e]["invited"]) for e in ELIG}
    n_unmapped=sum(x["actual"]["excluded"] for x in residual.values())
    match=all(x["counts_match"] for g in groups for x in g["by_eligibility"].values()) and all(x["counts_match"] for x in residual.values())
    disposition="withheld_unmapped" if q["unmapped_policy"]=="strict" and n_unmapped else "matched" if match else "mismatched"
    return dict(schema="pocket.lattice.l10.exclusion_disclosure_contract.v1",input_sha256=sha(canon(q)),availability_stdout_sha256=q["availability_stdout_sha256"],survey_stdout_sha256=m["survey"]["stdout_sha256"],analysis_stdout_sha256=m["analysis"]["stdout_sha256"],scope="Caller-declared exclusion reason groups and claimed descriptive counts reconciled on supplied records; no inferred eligibility, population, data selection, quality judgement or report change.",unmapped_policy=q["unmapped_policy"],groups=groups,unmapped_by_eligibility=residual,unmapped_excluded_count=n_unmapped,denominators=den,all_claimed_counts_match=match,disposition=disposition,raw_ids_disclosed=False,raw_reasons_disclosed=False,raw_fields_disclosed=False,identity_inferred=False,actual_eligibility_inferred=False,population_inference_verified=False,report_modified=False,selection_performed=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);q=parse(raw);need(len(canon(q))<=LIMIT)
        out=canon(audit(q))+b"\n";need(len(out)<=OUTPUT);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_EXCLUSION_DISCLOSURE"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
