"""AQ12 V3-A: fixed evidence-linked, revision-aware synthetic lab manual."""
import copy
import datetime as dt
import hashlib
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

MAX_INPUT=2*1024*1024
MAX_RECEIPT=200000
ID=re.compile(r"[a-z][a-z0-9-]{0,38}")
HEX=re.compile(r"[0-9a-f]{64}")
RATIONAL=re.compile(r"-?[0-9]{1,100}(?:/[1-9][0-9]{0,99})?")
PINS={
    "manual_pinned.py":"043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53",
    "migration_pinned.py":"3b01046fd134a7321249cc0d5dec7248fd4e0728f460f306f5d2b3ddcb13a0dd",
    "reference_repair.py":"8dd2f6540e9d5288fe5dc7f77413f578df6d9fced3a4a290cade88eb0a29fdac",
}
PRODUCERS={
    "aq04-paired":"b425042e931c968d49aea9682ef9b90fe5490b5d",
    "aq08-contrast":"269f98f5df85e0572abfdf2dc22c5477941b75ef",
    "aq01-revision":"bb022d24b3bb1eccf4b39a7ec82547446bf6cc64",
}
DISCLAIMER="Synthetic descriptive receipt projections only. Links bind exact declared receipt bytes, not evidence supporting a statement, authenticity, permissions, source truth, statistical confidence, or real-world conclusions."

class Refusal(ValueError): pass
def insist(ok,reason="receipt_contract"):
    if not ok: raise Refusal(reason)
def keys(obj,names,reason="request_schema"):
    insist(isinstance(obj,dict) and set(obj)==set(names),reason)
def ident(s):
    insist(isinstance(s,str) and ID.fullmatch(s),"identifier");return s
def digest(s):
    insist(isinstance(s,str) and HEX.fullmatch(s),"digest");return s
def literal(s,limit):
    insist(isinstance(s,str) and 1<=len(s)<=limit and s==s.strip() and all(c.isprintable() for c in s),"literal");return s
def unique(pairs):
    result={}
    for k,v in pairs:
        insist(k not in result,"duplicate_json_key");result[k]=v
    return result
def reject_constant(_):raise Refusal("nonfinite")
def parse(raw):
    return json.loads(raw,object_pairs_hook=unique,parse_constant=reject_constant)
def q(x):
    insist(isinstance(x,str) and RATIONAL.fullmatch(x));return Fraction(x)
def count(n):
    insist(type(n) is int and 0<=n<=10**12);return n
def checks_true(x,names):
    insist(isinstance(x,dict) and set(x)==set(names) and all(v is True for v in x.values()))

def paired(r):
    checks_true(r["checks"],("difference_integral_conserved","duration_partition_exact","left_support_conserved","right_support_conserved","rollup_exact","upstream_checks_true"))
    insist(r["difference_order"]=="left_minus_right" and r["value_semantics"]=="constant")
    unit=literal(r["unit"],64)
    duration_keys=["duration_seconds","common_seconds","left_only_seconds","right_only_seconds","neither_seconds"]
    integral_keys=["left_common_value_seconds","right_common_value_seconds","difference_value_seconds"]
    def vals(b):
        d=[count(b[k]) for k in duration_keys];v=[q(b[k]) for k in integral_keys]
        insist(d[0]==sum(d[1:]) and v[2]==v[0]-v[1])
        if d[1]:
            insist(q(b["common_mean_difference"])==v[2]/d[1])
        else:insist(b["common_mean_difference"] is None and v==[0,0,0])
        return d+v
    def stamp(x):
        insist(isinstance(x,str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",x))
        return int(dt.datetime.strptime(x,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp())
    def accum(rows,target):
        insist(isinstance(rows,list) and 1<=len(rows)<=10000 and type(target) is int and target>0)
        total=[0]*8;last=None;first=None
        for b in rows:
            vs=vals(b);total=[a+b for a,b in zip(total,vs)]
            start,end=stamp(b["start"]),stamp(b["end"])
            insist(end-start==vs[0]==target and start%target==0 and (last is None or start==last))
            if first is None:first=start
            last=end
        return total,first,last
    summary=vals(r["summary"]);fine=accum(r["bins"],r["target_seconds"]);insist(fine[0]==summary)
    if r["rollup"] is not None:
        target=r["rollup"]["target_seconds"]
        insist(type(target) is int and target>r["target_seconds"] and target%r["target_seconds"]==0)
        insist(accum(r["rollup"]["bins"],target)==fine)
    return {"unit":unit,"duration_seconds":summary[0],"common_seconds":summary[1],
            "left_only_seconds":summary[2],"right_only_seconds":summary[3],"neither_seconds":summary[4],
            "difference_value_seconds":str(summary[-1]),"common_mean_difference":str(summary[-1]/summary[1]) if summary[1] else None}

def contrast(r):
    insist(r["schema"]=="aq08.two-measurement-contrast.v1" and r["difference_order"]=="left_minus_right")
    checks_true(r["checks"],("direct_variance_agrees","rank_agrees","scalar_multi_variance_agree","signed_contributions_conserved"))
    unit=literal(r["unit"],64)
    units=("m","kg","s","A","K","mol","cd");insist(unit in units+("1",))
    dim=[int(unit==u) for u in units]
    insist(r["output_dimension"]==dim and r["variance_dimension"]==[2*x for x in dim])
    d=q(r["left_value_exact"])-q(r["right_value_exact"]);insist(q(r["difference_exact"])==d)
    var=q(r["variance_exact"]);k=q(r["k_exact"])
    insist(var>=0 and k>=0 and r["zero_variance"] is (var==0))
    names=r["measurement_names"];insist(isinstance(names,list) and len(names)==2 and names[0]!=names[1] and all(isinstance(n,str) for n in names))
    diagonal=r["diagonal_contributions"];pair=r["pair_contributions"];insist(len(diagonal)==2 and len(pair)==1)
    insist([e["input"] for e in diagonal]==names and pair[0]["inputs"]==names)
    pieces=[q(e["variance_exact"]) for e in diagonal]+[q(pair[0]["variance_exact"])]
    insist(pieces[0]>=0 and pieces[1]>=0 and sum(pieces)==var)
    cov=r["covariance_receipt"]["covariance_exact"]
    insist(len(cov)==2 and all(len(row)==2 for row in cov))
    a,b,c,e=[q(z) for row in cov for z in row]
    insist(a>=0 and e>=0 and b==c and a*e>=b*b and pieces==[a,e,-2*b])
    matrix=r["matrix_receipt"]
    insist(matrix["output_names"]==["left_value","right_value","contrast"] and len(matrix["covariance_exact"])==3)
    insist(matrix["input_names"]==names and r["covariance_receipt"]["input_names"]==names and matrix["output_dimensions"]==[dim,dim,dim])
    rank=2 if a*e>b*b else 1 if a or e else 0
    insist(r["covariance_rank"]==r["covariance_receipt"]["covariance_rank"]==matrix["input_covariance_rank"]==rank)
    expected=[[a,b,a-b],[b,e,b-e],[a-b,b-e,var]]
    insist([[q(x) for x in row] for row in matrix["covariance_exact"]]==expected)
    margin=d*d;threshold=k*k*var
    insist(q(r["margin_squared_exact"])==margin and q(r["threshold_squared_exact"])==threshold)
    relation="below" if margin<threshold else "above" if margin>threshold else "equal"
    insist(r["margin_vs_threshold"]==relation)
    insist(r["difference_sign"]==("positive" if d>0 else "negative" if d<0 else "zero"))
    return {"unit":unit,"difference_exact":str(d),"variance_exact":str(var),"k_exact":str(k),
            "margin_squared_exact":str(margin),"threshold_squared_exact":str(threshold),"margin_vs_threshold":relation}

def identity(obj):
    insist(isinstance(obj,dict) and set(obj)=={"scheme","value"} and obj["scheme"] in ("doi","local") and isinstance(obj["value"],str))
    return (obj["scheme"],obj["value"])
def dossier(r):
    before,after=r["editions"]["before"],r["editions"]["after"]
    def edition(e):
        digest(e["input_sha256"]);records=e["records"];claims=e["claims"]
        insist(isinstance(records,list) and len(records)<=256 and isinstance(claims,list) and len(claims)<=128)
        for i,x in enumerate(records):
            insist(x["index"]==i);digest(x["record_sha256"])
            declaration={"identity":x["identity"],"title":x["title"],"source":x["source"],"rights":{"status":x["rights"]["declared_status"],"statement":x["rights"]["statement"]}}
            raw=json.dumps(declaration,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
            insist(hashlib.sha256(raw).hexdigest()==x["record_sha256"])
        by={}
        for c in claims:
            cid=c["id"];insist(isinstance(cid,str) and cid not in by and isinstance(c["statement"],str))
            grouped={}
            for i,ref in enumerate(c["references"]):
                insist(ref["index"]==i)
                ident=identity(ref["identity"])
                actual=[j for j,record in enumerate(records) if record["identity"] is not None and identity(record["identity"])==ident]
                insist(ref["candidate_record_indices"]==actual)
                status="missing" if not actual else "linked" if len(actual)==1 else "ambiguous"
                insist(ref["status"]==status)
                if ident not in grouped:grouped[ident]={"status":status,"reference_indices":[],"candidate_indices":actual,"candidate_hashes":sorted(records[j]["record_sha256"] for j in actual),"occurrences":0}
                grouped[ident]["reference_indices"].append(i);grouped[ident]["occurrences"]+=1
            by[cid]=(c["statement"],grouped)
        return by
    b,a=edition(before),edition(after);seen=set();counts=Counter()
    for ch in r["changes"]:
        cid=ch["claim_id"];insist(cid not in seen and cid in set(b)|set(a));seen.add(cid)
        old,br=b.get(cid,(None,{}));new,ar=a.get(cid,(None,{}))
        state="introduced" if old is None else "withdrawn" if new is None else "changed" if old!=new else "unchanged"
        insist(ch["statement_status"]==state and ch["before_statement"]==old and ch["after_statement"]==new);counts[state]+=1
        refseen=set()
        for ref in ch["references"]:
            ident=identity(ref["identity"]);insist(ident not in refseen and ident in set(br)|set(ar));refseen.add(ident)
            x,y=br.get(ident),ar.get(ident)
            for actual,expected in ((ref["before"],x),(ref["after"],y)):
                if expected is None:insist(actual is None)
                else:
                    insist(isinstance(actual,dict))
                    actual=actual.copy();actual["candidate_hashes"]=sorted(actual["candidate_hashes"]);insist(actual==expected)
            def semantic(z):
                return (z["status"],z["occurrences"],z["candidate_hashes"]) if z is not None else None
            change="introduced" if x is None else "withdrawn" if y is None else "changed" if semantic(x)!=semantic(y) else "unchanged"
            insist(ref["change"]==change)
        insist(refseen==set(br)|set(ar))
    insist(seen==set(b)|set(a))
    return {"before_input_sha256":before["input_sha256"],"after_input_sha256":after["input_sha256"],
            "changed_claims":counts["changed"],"introduced_claims":counts["introduced"],"withdrawn_claims":counts["withdrawn"],
            "unchanged_claims":counts["unchanged"],"after_missing_identities":sum(r["status"]=="missing" for _,rs in a.values() for r in rs.values()),
            "after_ambiguous_identities":sum(r["status"]=="ambiguous" for _,rs in a.values() for r in rs.values())}

def evidence_record(e):
    keys(e,("id","type","source_commit","receipt_json","sha256"));ident(e["id"]);digest(e["sha256"])
    kind=e["type"];insist(isinstance(kind,str) and kind in PRODUCERS,"producer_type")
    insist(isinstance(e["source_commit"],str) and re.fullmatch(r"[0-9a-f]{40}",e["source_commit"]),"source_commit")
    insist(isinstance(e["receipt_json"],str),"receipt_string")
    raw=e["receipt_json"].encode("utf-8")
    insist(len(raw)<=MAX_RECEIPT,"receipt_limit")
    result={"id":e["id"],"type":kind,"source_commit":e["source_commit"],"declared_sha256":e["sha256"],
            "actual_sha256":hashlib.sha256(raw).hexdigest(),"receipt_bytes":len(raw),"projection":None,"status":"invalid","reason":None}
    if result["actual_sha256"]!=e["sha256"]:result["reason"]="receipt_digest_mismatch"
    elif e["source_commit"]!=PRODUCERS[kind]:result["reason"]="producer_commit_mismatch"
    else:
        try:
            r=parse(raw)
            if kind=="aq04-paired":projection=paired(r)
            elif kind=="aq08-contrast":projection=contrast(r)
            else:projection=dossier(r)
            result.update(status="valid_projection",projection=projection)
        except (ValueError,KeyError,TypeError,IndexError,AttributeError,OverflowError,RecursionError):
            result["reason"]="receipt_contract"
    return result

def paragraph(text):return {"type":"paragraph","text":text}
def section(id,title,level,blocks):return {"id":id,"title":title,"level":level,"blocks":blocks}
def same_identity(e,ref):
    return e["type"]==ref["type"] and e["actual_sha256"]==ref["sha256"]
def build(edition,prior=None,relocations=None):
    keys(edition,("title","evidence","claims"));title=literal(edition["title"],160)
    evs=edition["evidence"];claims=edition["claims"]
    insist(isinstance(evs,list) and len(evs)<=24,"evidence_limit")
    insist(isinstance(claims,list) and len(claims)<=20,"claim_limit")
    evidence=[];by={}
    for e in evs:
        rec=evidence_record(e);eid=rec["id"];insist(eid not in by,"duplicate_evidence_id")
        by[eid]=rec;evidence.append(rec)
    overview=[paragraph(DISCLAIMER)]
    if relocations:
        overview.append(paragraph("Explicit caller-approved identical-receipt relocations: "+", ".join(f"{x} to {y}" for x,y in relocations.items())))
    sections=[section("overview","Audit scope",1,overview)];references=[];claimed=set()
    for c in claims:
        keys(c,("id","statement","references"));cid=ident(c["id"]);insist(cid not in claimed,"duplicate_claim_id");claimed.add(cid)
        statement=literal(c["statement"],1000);refs=c["references"];insist(isinstance(refs,list) and len(refs)<=8,"reference_limit")
        blocks=[paragraph(statement)]
        for i,r in enumerate(refs):
            keys(r,("evidence_id","type","sha256"));eid=ident(r["evidence_id"]);digest(r["sha256"])
            insist(isinstance(r["type"],str) and r["type"] in PRODUCERS,"producer_type")
            target="e-"+eid;actual=by.get(eid);effective=None
            if actual is None:
                old=prior.get(eid) if prior else None
                if old is not None and old["status"]=="valid_projection" and not same_identity(old,r):
                    status="removed_identity_mismatch";target=f"x-{cid}-{i}"
                else:status="missing_evidence"
            elif actual["status"]!="valid_projection":status="invalid_evidence"
            elif not same_identity(actual,r):status="reference_identity_mismatch";target=f"x-{cid}-{i}"
            else:status="linked_exact_receipt";effective=eid
            label=f"Reference {eid}, expected {r['type']} SHA-256 {r['sha256']}"
            blocks.append({"type":"reference","label":label,"target":target})
            references.append({"claim_id":cid,"index":i,"source":"c-"+cid,"block_index":i+1,"original_id":eid,
                               "expected_type":r["type"],"expected_sha256":r["sha256"],"target":target,"effective_id":effective,"status":status})
        sections.append(section("c-"+cid,"Claim "+cid,2,blocks))
    for rec in evidence:
        id=rec["id"];status=rec["status"]
        if status=="valid_projection":
            text=json.dumps(rec["projection"],sort_keys=True,separators=(",",":"),ensure_ascii=True)
            sections.append(section("e-"+id,"Evidence "+id,2,
                [paragraph(f"{rec['type']} declared producer commit {rec['source_commit']}"),paragraph("Exact receipt SHA-256 "+rec["actual_sha256"]),paragraph("Checked descriptive projection: "+text)]))
        else:
            sections.append(section("i-"+id,"Invalid evidence "+id,2,
                [paragraph(f"No claim link permitted: {rec['reason']}"),paragraph("Declared SHA-256 "+rec["declared_sha256"]),paragraph("Computed SHA-256 "+rec["actual_sha256"])]))
    manual={"title":title,"sections":sections}
    import manual_pinned
    compiled=manual_pinned.compile_manual(manual)
    return {"manual":manual,"compiled":compiled,"evidence":evidence,"references":references},by

def verify_pins():
    for filename,expected in PINS.items():
        insist(hashlib.sha256(Path(__file__).with_name(filename).read_bytes()).hexdigest()==expected,"pinned_source_mismatch")

def report(req):
    verify_pins()
    keys(req,("schema","old","new","apply","mappings"));insist(req["schema"]=="AQ12-V3-A-audit-manual-1","request_schema")
    insist(type(req["apply"]) is bool and isinstance(req["mappings"],list) and len(req["mappings"])<=24,"mapping_schema")
    insist(req["apply"] or not req["mappings"],"repair_not_opted_in")
    old,ob=build(req["old"]);new,nb=build(req["new"],ob);mapping={}
    destinations=set()
    for m in req["mappings"]:
        keys(m,("from","to"));a,b=ident(m["from"]),ident(m["to"])
        insist(a not in mapping and b not in destinations and a not in nb and a in ob and b in nb,"mapping_scope")
        x,y=ob[a],nb[b]
        insist(x["status"]==y["status"]=="valid_projection" and x["type"]==y["type"] and x["actual_sha256"]==y["actual_sha256"],"mapping_receipt_identity")
        mapping[a]=b;destinations.add(b)
    repaired=None;after=copy.deepcopy(new)
    if req["apply"]:
        # Record explicit relocation in the authored current manual, not an active redirect.
        new,nb=build(req["new"],ob,mapping)
        import reference_repair,manual_pinned
        edges=[{"from":"e-"+a,"to":"e-"+b} for a,b in mapping.items()]
        repaired=reference_repair.repair({"apply":True,"old":old["manual"],"new":new["manual"],"mappings":edges})
        after=copy.deepcopy(new);after["manual"]=repaired["manual"];after["compiled"]=manual_pinned.compile_manual(after["manual"])
        lookup={(r["source"],r["block_index"]):r for r in after["references"]}
        for change in repaired["repaired"]:
            r=lookup[(change["source"],change["block_index"])]
            dest=change["to"][2:]
            insist(r["status"]=="missing_evidence" and dest==mapping[r["original_id"]],"repair_reference_identity")
            insist(nb[dest]["type"]==r["expected_type"] and nb[dest]["actual_sha256"]==r["expected_sha256"],"repair_reference_identity")
            r.update(status="relocated_exact_receipt",effective_id=dest,target=change["to"])
    for edition in (old,new,after):
        refs=edition["references"];linked=sum(r["status"] in ("linked_exact_receipt","relocated_exact_receipt") for r in refs)
        insist(edition["compiled"]["counts"]["resolved"]==linked and edition["compiled"]["counts"]["broken"]==len(refs)-linked,"reference_conservation")
    return {"schema":"AQ12-V3-A-audit-manual-receipt-1","scope":DISCLAIMER,"old":old,"new_before_repair":new,
            "new_after_repair":after,"repair":repaired,"producer_commit_pins":PRODUCERS,"compiler_source_pins":PINS}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);insist(len(raw)<=MAX_INPUT,"input_limit")
        result=report(parse(raw));rc=0
    except Refusal as e:result={"error":str(e)};rc=2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError):
        result={"error":"invalid_request"};rc=2
    print(json.dumps(result,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False));return rc
if __name__=="__main__":sys.exit(main())
