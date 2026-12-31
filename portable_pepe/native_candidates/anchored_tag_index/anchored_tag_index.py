"""Literal source-anchored topic tags, not inferred relevance or facts."""
import hashlib,itertools,re
def text(v,n):
    return type(v) is str and len(v)<=n and not any(0xd800<=ord(c)<=0xdfff for c in v)
def index(a):
    if type(a) is not dict or set(a)!={"notes"} or type(a["notes"]) is not list or not 1<=len(a["notes"])<=64:
        raise ValueError("expected bounded notes")
    notes=a["notes"];seen=set();tags={};pairs={};anchors=0;untagged=[]
    for n in notes:
        if type(n) is not dict or set(n)!={"id","text","sha256","tags"}:raise ValueError("invalid note")
        nid,body,digest,claims=n["id"],n["text"],n["sha256"],n["tags"]
        if type(nid) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}",nid) or nid in seen or not text(body,8192) or type(digest) is not str or hashlib.sha256(body.encode()).hexdigest()!=digest or type(claims) is not list or len(claims)>64:
            raise ValueError("invalid note or source hash")
        seen.add(nid);local=set();exact_seen=set()
        for c in claims:
            if type(c) is not dict or set(c)!={"tag","start","end","quote"}:raise ValueError("invalid claim")
            tag,s,e,q=c["tag"],c["start"],c["end"],c["quote"]
            if not text(tag,64) or not tag or not tag.strip() or any(ord(x)<32 for x in tag) or type(s) is not int or type(e) is not int or not 0<=s<e<=len(body) or not text(q,256) or body[s:e]!=q:
                raise ValueError("anchor mismatch or invalid label")
            key=(tag,s,e)
            if key in exact_seen:raise ValueError("duplicate anchor")
            exact_seen.add(key);anchors+=1
            if anchors>256:raise ValueError("anchor limit")
            local.add(tag);tags.setdefault(tag,[]).append({"note_id":nid,"source_sha256":digest,"start":s,"end":e,"quote":q})
            if len(tags)>64:raise ValueError("tag limit")
        if not local:untagged.append(nid)
        for l,r in itertools.combinations(sorted(local),2):pairs.setdefault((l,r),[]).append(nid)
    return {"note_count":len(notes),"anchor_count":anchors,"tags":[{"tag":tag,"note_count":len({x["note_id"] for x in refs}),"anchors":sorted(refs,key=lambda x:(x["note_id"],x["start"],x["end"]))} for tag,refs in sorted(tags.items())],"cooccurrences":[{"left":l,"right":r,"note_ids":sorted(ids),"note_count":len(ids)} for (l,r),ids in sorted(pairs.items())],"untagged_note_ids":sorted(untagged),"scope":"Caller-labeled literal anchors only. Note-level cooccurrence is not truth, identity or relationship inference."}
