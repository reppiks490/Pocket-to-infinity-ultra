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
    remaining=set(tokens)
    for q in sorted(prefixes,key=lambda s:(-len(s),s)):
        found=next((t for t in sorted(remaining) if t.startswith(q)),None)
        if found is None:return False
        remaining.remove(found)
    return True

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
        hits=None;expanded=0
        for token in sorted(q):
            term_hits=set();i=bisect_left(self._vocabulary,token)
            while i<len(self._vocabulary) and self._vocabulary[i].startswith(token):
                expanded+=1
                if expanded>MAX_PREFIX_EXPANSIONS:return _empty("PREFIX_TOO_BROAD")
                term_hits.update(self._index._postings[self._vocabulary[i]])
                i+=1
            if hits is None:hits=term_hits
            else:hits.intersection_update(term_hits)
            if not hits:return first
        if len(hits or ())>MAX_PREFIX_CANDIDATES:return _empty("PREFIX_TOO_BROAD")
        candidates=[]
        for i in hits or ():
            row=self._index._rows[i]
            if _covers(q,row.name_tokens):score,reason=6,"name_prefix_tokens"
            elif any(_covers(q,a) for a in row.alias_tokens):score,reason=7,"explicit_alias_prefix_tokens"
            elif _covers(q,row.descriptive_tokens):score,reason=8,"name_description_prefix_tokens"
            else:continue
            candidates.append({"id":row.idx,"score":score,"reason":reason,"declared_state":row.state})
        if not candidates:return first
        candidates.sort(key=lambda x:(x["score"],x["id"]))
        ties=sum(c["score"]==candidates[0]["score"] for c in candidates)
        return {"status":"AMBIGUOUS" if ties>1 else "PREFIX_REVIEW","suggested_id":None,
                "best_ties":ties,"candidates":candidates[:k],"invocation_authorized":False,
                "scope":"advisory_supplied_descriptors_only"}

def prepare_prefix(descriptors):
    index=intent.prepare(descriptors)
    return PreparedPrefixDiscovery(index,tuple(sorted(index._postings)))
