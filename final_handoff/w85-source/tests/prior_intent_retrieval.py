"""Bounded, advisory intent ranking of explicitly supplied descriptors.

Not a catalog reader, resolver, execution planner, permission or route.
Normalization affects search only; never changes stored identity.
"""
import re
import unicodedata

MAX_DESCRIPTORS=1000
MAX_FIELD_BYTES=4096
MAX_ALIASES=16
MAX_TOTAL_BYTES=2*1024*1024
TOKENS=re.compile(r"[^\W_]+",re.UNICODE)
STATES={"declared","unverified","blocked","quarantined","unknown"}

def checked(value):
    if not isinstance(value,str) or len(value)>MAX_FIELD_BYTES:
        raise ValueError("bounded text required")
    try:
        size=len(value.encode("utf-8"))
    except UnicodeError:
        raise ValueError("invalid scalar text") from None
    if size>MAX_FIELD_BYTES or any(ord(c)<32 or 127<=ord(c)<=159 for c in value):
        raise ValueError("invalid or oversized text")
    return size

def norm(value):
    return unicodedata.normalize("NFKC",value).casefold()

def tokens(value):
    return frozenset(TOKENS.findall(norm(value)))

def rank(query,descriptors,*,k=10):
    checked(query)
    q=tokens(query)
    if not query.strip() or not q or len(q)>128:
        raise ValueError("bounded nonempty intent tokens required")
    if type(k) is not int or not 1<=k<=100:
        raise ValueError("bounded positive result limit required")
    if type(descriptors) not in (list,tuple) or len(descriptors)>MAX_DESCRIPTORS:
        raise ValueError("bounded descriptor list required")
    seen=set()
    candidates=[]
    total=0
    nq=norm(query)
    for row in descriptors:
        if type(row) is not dict or set(row)!={"id","name","aliases","description","state"}:
            raise ValueError("descriptor shape invalid")
        idx=row["id"]
        if type(idx) is not int or not 0<=idx<10**18 or idx in seen:
            raise ValueError("invalid or ambiguous descriptor ID")
        seen.add(idx)
        name,aliases,description,state=(row[key] for key in ("name","aliases","description","state"))
        if type(aliases) not in (list,tuple) or len(aliases)>MAX_ALIASES:
            raise ValueError("bounded explicit aliases required")
        total+=sum(checked(value) for value in (name,description,state,*aliases))
        if total>MAX_TOTAL_BYTES or not name.strip() or state not in STATES:
            raise ValueError("descriptor budget or state invalid")
        normalized_name=norm(name)
        normalized_aliases={norm(a) for a in aliases}
        nt=tokens(name)
        at=[tokens(a) for a in aliases]
        dt=tokens(description)
        if query==name: score,reason=0,"exact_name"
        elif nq==normalized_name: score,reason=1,"normalized_name"
        elif nq in normalized_aliases: score,reason=2,"explicit_alias"
        elif q<=nt: score,reason=3,"name_tokens"
        elif any(q<=a for a in at): score,reason=4,"alias_tokens"
        elif q<=(nt|dt): score,reason=5,"name_and_description_tokens"
        else: continue
        candidates.append({"id":idx,"score":score,"reason":reason,"declared_state":state})
    candidates.sort(key=lambda c:(c["score"],c["id"]))
    ties=sum(c["score"]==candidates[0]["score"] for c in candidates) if candidates else 0
    status=("NO_MATCH" if not candidates else "AMBIGUOUS" if ties>1 else
            "DISCOVERY_ONLY" if candidates[0]["declared_state"]=="declared" else "REVIEW_REQUIRED")
    return {"status":status,
            "suggested_id":candidates[0]["id"] if status=="DISCOVERY_ONLY" else None,
            "best_ties":ties,"candidates":candidates[:k],"invocation_authorized":False,
            "scope":"advisory_supplied_descriptors_only"}
