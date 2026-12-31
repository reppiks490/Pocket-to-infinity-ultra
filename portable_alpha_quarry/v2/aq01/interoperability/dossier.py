"""Offline synthetic scholarly dossier intake; no factual/rights verification."""
import datetime as dt, json, re, sys
MAX_BYTES=1048576
DOI=re.compile(r"10\.[0-9]{4,9}/[A-Za-z0-9._()/\-]{1,200}")
LOCAL=re.compile(r"[A-Za-z0-9][A-Za-z0-9._\-]{0,63}")
STAMP=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
RIGHTS={"public_domain","open_license","restricted","unknown"}
def fail():raise ValueError("invalid_request")
def uniq(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail()
        d[k]=v
    return d
def shape(x,fields):
    if type(x) is not dict or set(x)!=set(fields):fail()
def label(x,limit,nullable=False):
    if x is None and nullable:return None
    if type(x) is not str or not 1<=len(x)<=limit or not x.strip() or any(ord(c)<32 or ord(c)==127 or 0xd800<=ord(c)<=0xdfff for c in x):fail()
    return x
def time(x):
    if x is None:return None
    if type(x) is not str or not STAMP.fullmatch(x):fail()
    try:dt.datetime.fromisoformat(x[:-1]+"+00:00")
    except ValueError:fail()
    return x
def identity(x,nullable=False):
    if x is None and nullable:return None
    shape(x,("scheme","value"))
    v=x["value"];s=x["scheme"]
    if type(v) is not str:fail()
    if s=="doi":
        if v.startswith("https://doi.org/"):v=v[len("https://doi.org/"):]
        if not DOI.fullmatch(v):fail()
        return ("doi",v.lower())
    if s=="local" and LOCAL.fullmatch(v):return ("local",v)
    fail()
def idobj(key):
    return None if key is None else {"scheme":key[0],"value":key[1]}
def quote(s):return json.dumps(s,ensure_ascii=True,separators=(",",":"))
def build(req):
    shape(req,("records","claims"))
    records,claims=req["records"],req["claims"]
    if type(records) is not list or len(records)>256 or type(claims) is not list or not 1<=len(claims)<=128:fail()
    inventory=[];lookup={}
    for i,r in enumerate(records):
        shape(r,("identity","title","source","rights"))
        k=identity(r["identity"],True)
        title=label(r["title"],1024,True)
        src=r["source"];shape(src,("locator","observed_at"))
        loc=label(src["locator"],512,True);observed=time(src["observed_at"])
        rights=r["rights"];shape(rights,("status","statement"))
        rs=rights["status"];statement=label(rights["statement"],512,True)
        if type(rs) is not str or rs not in RIGHTS:fail()
        flags=[]
        if k is None:flags.append("missing_identity")
        else:lookup.setdefault(k,[]).append(i)
        if title is None:flags.append("missing_title")
        if loc is None:flags.append("missing_source_locator")
        if observed is None:flags.append("unknown_observed_at")
        if rs=="unknown":flags.append("unknown_rights")
        if rs=="restricted":flags.append("declared_restricted")
        if statement is None:flags.append("missing_rights_statement")
        inventory.append({"index":i,"identity":idobj(k),"title":title,"source":{"locator":loc,"observed_at":observed},"rights":{"declared_status":rs,"statement":statement},"flags":flags})
    for indices in lookup.values():
        if len(indices)>1:
            for i in indices:inventory[i]["flags"].append("ambiguous_identity")
    output=[];claim_ids=set();used=set();total_refs=0
    for c in claims:
        shape(c,("id","statement","references"))
        cid=label(c["id"],64);ct=label(c["statement"],2048)
        if not LOCAL.fullmatch(cid) or cid in claim_ids:fail()
        claim_ids.add(cid)
        refs=c["references"]
        if type(refs) is not list or len(refs)>64:fail()
        total_refs+=len(refs)
        if total_refs>4096:fail()
        resolved=[];first={};linked=set();flags=[]
        if not refs:flags.append("no_references")
        for idx,ref in enumerate(refs):
            k=identity(ref)
            matches=lookup.get(k,[])
            state="missing" if not matches else ("ambiguous" if len(matches)>1 else "linked")
            used.update(matches)
            duplicate=first.get(k)
            if duplicate is None:first[k]=idx
            else:flags.append("repeated_reference")
            if state!="linked":flags.append(state+"_reference")
            else:
                linked.add(k)
                if inventory[matches[0]]["flags"]:flags.append("linked_record_requires_review")
            resolved.append({"index":idx,"identity":idobj(k),"status":state,"candidate_record_indices":matches,"duplicate_of":duplicate})
        output.append({"id":cid,"statement":ct,"references":resolved,"distinct_linked_count":len(linked),"flags":list(dict.fromkeys(flags)),"status":"review_required" if flags else "structurally_linked"})
    needs=any(x["flags"] for x in inventory) or any(x["flags"] for x in output)
    report={"status":"review_required" if needs else "structurally_linked","disclaimer":"Caller citation links and source/rights declarations only; no factual support, source authenticity, availability or permission verified.","records":inventory,"claims":output,"unused_record_indices":[i for i in range(len(records)) if i not in used],"counts":{"records":len(records),"claims":len(claims),"reference_occurrences":total_refs}}
    # Quote each data field so it cannot inject a report row, even if Unicode.
    lines=["RESEARCH EVIDENCE DOSSIER — "+report["status"],report["disclaimer"]]
    for r in inventory:
        lines.append("RECORD "+str(r["index"])+" "+quote(r["identity"])+" TITLE "+quote(r["title"]))
        lines.append("  SOURCE "+quote(r["source"])+" RIGHTS DECLARATION "+quote(r["rights"])+" FLAGS "+quote(r["flags"]))
    for c in output:
        lines.append("CLAIM "+quote(c["id"])+" "+quote(c["statement"])+" "+c["status"])
        for r in c["references"]:
            lines.append("  REF "+str(r["index"])+" "+quote(r["identity"])+" "+r["status"]+" CANDIDATES "+quote(r["candidate_record_indices"])+" DUPLICATE_OF "+quote(r["duplicate_of"]))
        lines.append("  DISTINCT LINKS "+str(c["distinct_linked_count"])+" FLAGS "+quote(c["flags"]))
    lines.append("UNUSED RECORDS "+quote(report["unused_record_indices"]))
    return {"report":report,"plain_text":"\n".join(lines)+"\n"}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:fail()
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=uniq,parse_constant=lambda _:fail())
        print(json.dumps(build(req),ensure_ascii=True,separators=(",",":")));return 0
    except (ValueError,TypeError,RecursionError,UnicodeError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
