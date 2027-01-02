"""Explicit bounded prefix-only advisory fallback on reviewed prepared index.

Never falls back past a known exact/normal/token candidate or an abstention.
Prefix candidates are review-only, never executable route selections.
"""
from bisect import bisect_left
from dataclasses import dataclass
import intent_retrieval as intent

MAX_PREFIX_EXPANSIONS=128
MAX_PREFIX_CANDIDATES=256
MIN_PREFIX_CHARS=3

def _covers(prefixes,tokens):
    # Prefix candidate sets are nested or disjoint. Assign longest first to
    # distinct tokens; do not count one token twice or stitch aliases together.
    remaining=sorted(tokens)
    for q in sorted(prefixes,key=lambda s:(-len(s),s)):
        # Prefix matches form a contiguous lexical run; the first lower
        # bound is exactly the previously selected smallest available token.
        i=bisect_left(remaining,q)
        if i==len(remaining) or not remaining[i].startswith(q):return False
        remaining.pop(i)
    return True

def _prefix_range(vocabulary,prefix):
    # Lexicographic interval [prefix, next_prefix). No posting expansion
    # is required to establish that any query term has no matching token.
    lo=bisect_left(vocabulary,prefix)
    for i in range(len(prefix)-1,-1,-1):
        if ord(prefix[i])<0x10ffff:
            return lo,bisect_left(vocabulary,prefix[:i]+chr(ord(prefix[i])+1))
    return lo,len(vocabulary)

def _empty(status):
    return {"status":status,"suggested_id":None,"best_ties":0,"candidates":[],
            "invocation_authorized":False,"scope":"advisory_supplied_descriptors_only"}

@dataclass(frozen=True)
class PreparedPrefixDiscovery:
    _index:intent.PreparedIntentIndex
    _vocabulary:tuple

    @property
    def snapshot_sha256(self):return self._index.snapshot_sha256

    def rank(self,query,*,k=10):
        first=self._index.rank(query,k=k)
        if first["status"]!="NO_MATCH":return first
        q=intent.tokens(query)
        if any(len(token)<MIN_PREFIX_CHARS for token in q):return _empty("PREFIX_TOO_SHORT")
        ranges=[_prefix_range(self._vocabulary,token) for token in sorted(q)]
        if any(lo==hi for lo,hi in ranges):return first
        hits=None;expanded=0
        for lo,hi in ranges:
            expanded+=hi-lo
            if expanded>MAX_PREFIX_EXPANSIONS:return _empty("PREFIX_TOO_BROAD")
            term_hits=set()
            for i in range(lo,hi):term_hits.update(self._index._postings[self._vocabulary[i]])
            if hits is None:hits=term_hits
            else:hits.intersection_update(term_hits)
            if not hits:return first
        if len(hits or ())>MAX_PREFIX_CANDIDATES:return _empty("PREFIX_TOO_BROAD")
        candidates=[]
        risky=set()
        for i in hits or ():
            row=self._index._rows[i]
            if _covers(q,row.name_tokens):score,reason=6,"name_prefix_tokens"
            elif any(_covers(q,a) for a in row.alias_tokens):score,reason=7,"explicit_alias_prefix_tokens"
            elif _covers(q,row.descriptive_tokens):score,reason=8,"name_description_prefix_tokens"
            else:continue
            candidates.append({"id":row.idx,"score":score,"reason":reason,"declared_state":row.state})
            if row.display_review:risky.add(row.idx)
        if not candidates:return first
        candidates.sort(key=lambda x:(x["score"],x["id"]))
        ties=sum(c["score"]==candidates[0]["score"] for c in candidates)
        result={"status":"AMBIGUOUS" if ties>1 else "PREFIX_REVIEW","suggested_id":None,
                "best_ties":ties,"candidates":candidates[:k],"invocation_authorized":False,
                "scope":"advisory_supplied_descriptors_only"}
        best=candidates[:ties]
        display=sum(c["id"] in risky for c in best)
        nondeclared=sum(c["declared_state"]!="declared" for c in best)
        if display or nondeclared:
            result["best_candidate_review"]={"display_control_ids":display,"nondeclared_state_ids":nondeclared,"scope":"all_tied_best_candidates_before_limit"}
        return result

def prepare_prefix(descriptors):
    index=intent.prepare(descriptors)
    return PreparedPrefixDiscovery(index,tuple(sorted(index._postings)))
