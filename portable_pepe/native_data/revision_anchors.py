"""Reconcile literal note anchors between explicitly supplied text revisions."""
import hashlib,json,re
ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
def digest(s):
    if type(s) is not str or len(s.encode("utf-8","strict"))>262144:raise ValueError("invalid text")
    return hashlib.sha256(s.encode("utf-8")).hexdigest()
def reconcile(a):
    if type(a) is not dict or set(a)!={"previous","current","previous_sha256","anchors"}:raise ValueError("invalid envelope")
    p,c=a["previous"],a["current"];pd,cd=digest(p),digest(c)
    if pd!=a["previous_sha256"]:raise ValueError("previous revision mismatch")
    rows=a["anchors"]
    if type(rows) is not list or len(rows)>256:raise ValueError("anchor limit")
    if len(rows)*len(c)>8_000_000:raise ValueError("matching work limit")
    results=[];ids=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"id","start","end","quote"}:raise ValueError("invalid anchor")
        ident,s,e,q=r["id"],r["start"],r["end"],r["quote"]
        if type(ident) is not str or not ID.fullmatch(ident) or ident in ids:raise ValueError("invalid ID")
        if type(s) is not int or type(e) is not int or not 0<=s<e<=len(p) or type(q) is not str or not 1<=len(q)<=4096 or p[s:e]!=q:raise ValueError("previous anchor mismatch")
        ids.add(ident);hits=[];offset=0;count=0
        while True:
            at=c.find(q,offset)
            if at<0:break
            if len(hits)<16:hits.append(at)
            count+=1;offset=at+1
        if p==c:state="unchanged_revision";selected=s
        elif count==1:state="unique_literal_candidate";selected=hits[0]
        elif count:state="ambiguous";selected=None
        else:state="missing";selected=None
        results.append({"id":ident,"previous_start":s,"previous_end":e,"quote":q,"status":state,"current_candidate_start":selected,"current_candidate_end":None if selected is None else selected+len(q),"occurrence_count":count,"first_16_occurrences":hits})
    out={"previous_sha256":pd,"current_sha256":cd,"anchors":results,"offset_unit":"unicode_codepoint","scope":"Literal candidate alignment only; not semantic continuity or source truth."}
    if len(json.dumps(out,ensure_ascii=True,separators=(",",":")))>1048576:raise ValueError("output limit")
    return out
