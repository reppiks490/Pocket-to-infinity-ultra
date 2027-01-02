"""Bounded, advisory intent ranking of explicitly supplied descriptors.

Not a catalog reader, resolver, execution planner, permission or route.
Normalization affects search only; never changes stored identity.
"""
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from types import MappingProxyType

MAX_DESCRIPTORS=1000
MAX_FIELD_BYTES=4096
MAX_ALIASES=16
MAX_TOTAL_BYTES=2*1024*1024
TOKENS=re.compile(r"[^\W_]+",re.UNICODE)
STATES={"declared","unverified","blocked","quarantined","unknown"}
# A bounded, explicit review set, not a universal Unicode safety policy.
# Preserve original identity and ordinary joiners/variation selectors.
DISPLAY_REVIEW_CONTROLS=frozenset(
    "\u061c\u200b\u200e\u200f\u2060\ufeff"
    "\u2028\u2029\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069"
)
def display_risk(value):
    return any(ch in DISPLAY_REVIEW_CONTROLS for ch in value)

def checked(value):
    if type(value) is not str or len(value)>MAX_FIELD_BYTES:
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


MAX_INDEX_MEMBERSHIPS=100_000

@dataclass(frozen=True)
class _Descriptor:
    idx: int
    name: str
    aliases: tuple
    description: str
    state: str
    normalized_name: str
    canonical_name: str
    compatibility_name: str
    normalized_aliases: frozenset
    name_tokens: frozenset
    alias_tokens: tuple
    descriptive_tokens: frozenset
    all_tokens: frozenset
    display_review: bool


def _query(query,k):
    checked(query)
    q=tokens(query)
    if not query.strip() or not q or len(q)>128:
        raise ValueError("bounded nonempty intent tokens required")
    if type(k) is not int or not 1<=k<=100:
        raise ValueError("bounded positive result limit required")
    return q,norm(query)


def _compile(descriptors):
    if type(descriptors) not in (list,tuple) or len(descriptors)>MAX_DESCRIPTORS:
        raise ValueError("bounded descriptor list required")
    seen=set()
    total=0
    for row in descriptors:
        if type(row) is not dict or len(row)!=5 or any(type(key) is not str or key not in {"id","name","aliases","description","state"} for key in row):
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
        aliases=tuple(aliases)
        nt=tokens(name)
        at=tuple(tokens(a) for a in aliases)
        dt=nt|tokens(description)
        yield _Descriptor(idx,name,aliases,description,state,norm(name),unicodedata.normalize("NFC",name),unicodedata.normalize("NFKC",name),frozenset(norm(a) for a in aliases),
                          nt,at,dt,dt.union(*at),
                          any(display_risk(x) for x in (name,description,*aliases)))


def _rank(query,q,nq,rows,k):
    candidates=[]
    risky=set()
    canonical_query=unicodedata.normalize("NFC",query)
    canonical_matches=0
    compatibility_query=unicodedata.normalize("NFKC",query)
    compatibility_matches=0
    exact_name_ids=set()
    exact_name_lower_forms=set()
    exact_alias_ids=set()
    for row in rows:
        if query==row.name: score,reason=0,"exact_name"
        elif nq==row.normalized_name: score,reason=1,"normalized_name"
        elif nq in row.normalized_aliases: score,reason=2,"explicit_alias"
        elif q<=row.name_tokens: score,reason=3,"name_tokens"
        elif any(q<=a for a in row.alias_tokens): score,reason=4,"alias_tokens"
        elif q<=row.descriptive_tokens: score,reason=5,"name_and_description_tokens"
        else: continue
        candidates.append({"id":row.idx,"score":score,"reason":reason,"declared_state":row.state})
        if row.canonical_name==canonical_query:canonical_matches+=1
        if row.compatibility_name==compatibility_query:compatibility_matches+=1
        if nq==row.normalized_name:
            exact_name_ids.add(row.idx)
            exact_name_lower_forms.add(row.compatibility_name.lower())
        if nq in row.normalized_aliases:exact_alias_ids.add(row.idx)
        if row.display_review:risky.add(row.idx)
    candidates.sort(key=lambda c:(c["score"],c["id"]))
    ties=sum(c["score"]==candidates[0]["score"] for c in candidates) if candidates else 0
    status=("NO_MATCH" if not candidates else "AMBIGUOUS" if ties>1 else
            "DISCOVERY_ONLY" if candidates[0]["declared_state"]=="declared" else "REVIEW_REQUIRED")
    # Preserve blocked/ambiguous precedence. Never strip or silently repair
    # display controls; retain ranked candidates for explicit human review.
    query_risk=display_risk(query)
    top_risk=bool(candidates and candidates[0]["id"] in risky)
    review_reason=None
    if status in ("DISCOVERY_ONLY","NO_MATCH") and (query_risk or top_risk):
        status="DISPLAY_REVIEW_REQUIRED"
        review_reason="DISPLAY_CONTROL_IN_QUERY" if query_risk else "DISPLAY_CONTROL_IN_TOP_DESCRIPTOR"
    # Preserve raw exact-name ranking and all stored identities. Canonical
    # Unicode equivalents can appear identical; don't single out one ID just
    # because the caller supplied one of the exact byte spellings. Check all
    # candidates before truncation, not just the requested top-k.
    if status=="DISCOVERY_ONLY" and canonical_matches>1:
        status="CANONICAL_NAME_REVIEW_REQUIRED"
        review_reason="CANONICALLY_EQUIVALENT_NAMES"
    # Compatibility normalization also collapses ligatures, width and some
    # presentation forms. This is a review signal, not identity equivalence.
    # Keep case distinctions and stronger canonical/display/blocked precedence.
    if status=="DISCOVERY_ONLY" and compatibility_matches>1:
        status="COMPATIBILITY_NAME_REVIEW_REQUIRED"
        review_reason="COMPATIBILITY_EQUIVALENT_NAMES"
    # A direct name and a distinct explicit alias can both claim the same
    # exact normalized query; preserve rank but require human disambiguation.
    alias_claimants=exact_name_ids|exact_alias_ids
    if status=="DISCOVERY_ONLY" and candidates[0]["id"] in exact_name_ids and (exact_alias_ids-{candidates[0]["id"]}):
        status="ALIAS_NAME_REVIEW_REQUIRED"
        review_reason="DISTINCT_NAME_AND_ALIAS_CLAIMANTS"
    # Full casefold can collapse distinct lowercase forms (e.g. sharp-s vs
    # ss, final sigma vs sigma) beyond ordinary case differences. Preserve
    # the exact-name rank and stronger existing reviews, but do not suggest
    # a single stored ID when this additional fold-only collision is known.
    if status=="DISCOVERY_ONLY" and len(exact_name_lower_forms)>1:
        status="CASEFOLD_NAME_REVIEW_REQUIRED"
        review_reason="DISTINCT_LOWERCASE_FORMS_WITH_SAME_CASEFOLD"
    result={"status":status,
            "suggested_id":candidates[0]["id"] if status=="DISCOVERY_ONLY" else None,
            "best_ties":ties,"candidates":candidates[:k],"invocation_authorized":False,
            "scope":"advisory_supplied_descriptors_only"}
    # Preserve denial/ambiguity precedence while surfacing the query's
    # display-control condition that the primary status otherwise masks.
    if query_risk and status in ("AMBIGUOUS","REVIEW_REQUIRED"):
        result["query_display_review"]=True
    if ties>1:
        best=candidates[:ties]
        display=sum(c["id"] in risky for c in best)
        nondeclared=sum(c["declared_state"]!="declared" for c in best)
        if display or nondeclared:
            result["best_candidate_review"]={"display_control_ids":display,
                "nondeclared_state_ids":nondeclared,"scope":"all_tied_best_candidates_before_limit"}
    if review_reason is not None:result["review_reason"]=review_reason
    if status=="CANONICAL_NAME_REVIEW_REQUIRED":result["canonical_name_matches"]=canonical_matches
    if status=="COMPATIBILITY_NAME_REVIEW_REQUIRED":result["compatibility_name_matches"]=compatibility_matches
    if status=="ALIAS_NAME_REVIEW_REQUIRED":result["exact_name_alias_claimant_ids"]=len(alias_claimants)
    if status=="CASEFOLD_NAME_REVIEW_REQUIRED":result["casefold_name_matches"]=len(exact_name_ids)
    return result


def rank(query,descriptors,*,k=10):
    q,nq=_query(query,k)
    return _rank(query,q,nq,_compile(descriptors),k)


@dataclass(frozen=True)
class PreparedIntentIndex:
    """Immutable advisory snapshot cache. Caller must re-prepare changed data."""
    _rows: tuple
    _postings: MappingProxyType
    snapshot_sha256: str

    def rank(self,query,*,k=10):
        q,nq=_query(query,k)
        # Every scoring tier requires all query tokens to occur somewhere in
        # that descriptor. Intersect postings only to shortlist; run the same
        # scoring and abstention logic over all shortlisted candidates.
        posting_lists=[self._postings.get(token,frozenset()) for token in q]
        posting_lists.sort(key=len)
        hits=set(posting_lists[0])
        for posting in posting_lists[1:]:
            hits.intersection_update(posting)
            if not hits: break
        return _rank(query,q,nq,(self._rows[i] for i in hits),k)


def prepare(descriptors):
    rows=tuple(sorted(_compile(descriptors),key=lambda r:r.idx))
    postings={}
    memberships=0
    for i,row in enumerate(rows):
        memberships+=len(row.all_tokens)
        if memberships>MAX_INDEX_MEMBERSHIPS:
            raise ValueError("bounded index token memberships exceeded")
        for token in row.all_tokens:
            postings.setdefault(token,set()).add(i)
    canonical=[{"id":r.idx,"name":r.name,"aliases":sorted(r.aliases),
                "description":r.description,"state":r.state} for r in rows]
    payload=json.dumps(canonical,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    return PreparedIntentIndex(rows,MappingProxyType({k:frozenset(v) for k,v in postings.items()}),
                               hashlib.sha256(payload).hexdigest())
