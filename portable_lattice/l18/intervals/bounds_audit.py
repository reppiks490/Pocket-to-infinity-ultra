"""Exact closed-bound compatibility diagnostics over supplied L18 contexts."""
import collections
from decimal import Context,localcontext
import hashlib
import itertools
import json
import sys

from portable_lattice.l18 import reconcile

CLAIM_KEYS=(reconcile.CLAIM_KEYS-{'value'})|{'lower','upper'}
MAX_OUTPUT=16*1024*1024


def _canon(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def _sha(v):return hashlib.sha256(_canon(v)).hexdigest()
def _identity(i):return dict(measurement_id=i[0],source_id=i[1],revision_id=i[2])
def _context(g):return dict(measurement_id=g[0],window_start=g[1],window_end=g[2],unit=g[3])
def _text(d):return reconcile._text(d)


def audit(claims):
    """Validate each endpoint with exact L18, compare only unambiguous groups."""
    if type(claims) is not list or len(claims)>reconcile.MAX_CLAIMS:
        raise ValueError('Invalid claims array.')
    lower=[];upper=[]
    for r in claims:
        reconcile._schema(r,CLAIM_KEYS)
        common={k:v for k,v in r.items() if k not in ('lower','upper')}
        lower.append(dict(**common,value=r['lower']))
        upper.append(dict(**common,value=r['upper']))
    endpoint_inputs=[dict(claims=sorted(rows,key=_canon),tolerance='0') for rows in (lower,upper)]
    endpoint_results=[reconcile.audit(q) for q in endpoint_inputs]
    identities=collections.defaultdict(collections.Counter)
    groups=collections.defaultdict(set)
    for r in claims:
        g=(r['measurement_id'],r['window_start'],r['window_end'],r['unit'])
        ident=(r['measurement_id'],r['source_id'],r['revision_id'])
        lo,hi=reconcile._decimal(r['lower']),reconcile._decimal(r['upper'])
        if lo>hi:raise ValueError('Inverted closed interval.')
        identities[ident][g,lo,hi]+=1
        groups[g].add((ident,lo,hi))
    duplicates=[];conflicts=[];conflict_ids=set()
    for ident,counter in sorted(identities.items()):
        variants=[]
        for (g,lo,hi),n in sorted(counter.items()):
            v=dict(**_context(g),lower=_text(lo),upper=_text(hi),count=n)
            variants.append(v)
            if n>1:duplicates.append(dict(**_identity(ident),**{k:x for k,x in v.items() if k!='measurement_id'}))
        if len(variants)>1:
            conflict_ids.add(ident);conflicts.append(dict(**_identity(ident),variants=variants))

    out=[]
    with localcontext(Context(prec=140)):
        for g,items in sorted(groups.items()):
            by_source=collections.defaultdict(list)
            for ident,lo,hi in sorted(items):
                by_source[ident[1]].append((ident,lo,hi))
            names=sorted(by_source)
            ambiguous=[s for s in names if len(by_source[s])>1]
            conflict=any(ident in conflict_ids for ident,_,_ in items)
            reasons=[]
            if len(names)<2:reasons.append('INSUFFICIENT_DISTINCT_SOURCES')
            if ambiguous:reasons.append('AMBIGUOUS_SOURCE')
            if conflict:reasons.append('REVISION_CONFLICT')
            qualified=not reasons
            intersection=gap=counts=max_lower_sources=min_upper_sources=max_lower_value=min_upper_value=None
            if qualified:
                intervals=[(s,by_source[s][0][1],by_source[s][0][2]) for s in names]
                max_lower=max(lo for _,lo,_ in intervals)
                min_upper=min(hi for _,_,hi in intervals)
                max_lower_value=_text(max_lower);min_upper_value=_text(min_upper)
                max_lower_sources=[s for s,lo,_ in intervals if lo==max_lower]
                min_upper_sources=[s for s,_,hi in intervals if hi==min_upper]
                intersection=dict(lower=_text(max_lower),upper=_text(min_upper)) if max_lower<=min_upper else None
                gap=_text(max(0,max_lower-min_upper))
                counts=dict(total=0,overlap=0,touching=0,disjoint=0)
                for (_,a,b),(_,c,d) in itertools.combinations(intervals,2):
                    l=max(a,c);h=min(b,d)
                    counts['total']+=1
                    counts['overlap' if l<h else 'touching' if l==h else 'disjoint']+=1
            out.append(dict(**_context(g),qualified=qualified,blocker_codes=reasons,
                            source_count=len(names),ambiguous_sources=ambiguous,revision_conflict=conflict,
                            sources=[dict(source_id=s,claims=[dict(revision_id=i[2],lower=_text(lo),upper=_text(hi))
                                      for i,lo,hi in by_source[s]]) for s in names],
                            intersection=intersection,gap=gap,max_lower=max_lower_value,min_upper=min_upper_value,
                            max_lower_sources=max_lower_sources,
                            min_upper_sources=min_upper_sources,pair_counts=counts))
    return dict(schema='pocket.lattice.l18.closed_bounds.v1',
                scope='Supplied closed interval compatibility only; no probabilistic or truth inference.',
                counts=dict(input_claims=len(claims),unique_claims=sum(len(v) for v in identities.values()),
                            duplicate_extra_rows=sum(d['count']-1 for d in duplicates),
                            conflicting_revision_ids=len(conflicts),groups=len(out),
                            qualified_groups=sum(x['qualified'] for x in out)),
                groups=out,repeated_intervals=duplicates,conflicting_revisions=conflicts,
                endpoint_validation={name:dict(input_sha256=_sha(inp),output_sha256=_sha(result),validated=True)
                                     for name,inp,result in zip(('lower','upper'),endpoint_inputs,endpoint_results)})


def main():
    try:
        raw=sys.stdin.buffer.read(reconcile.MAX_INPUT_BYTES+1)
        if len(raw)>reconcile.MAX_INPUT_BYTES:raise ValueError('Oversize request.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=reconcile._unique,parse_int=reconcile._number,
                       parse_float=reconcile._number,parse_constant=reconcile._number)
        reconcile._schema(req,{'claims'})
        result=audit(req['claims']);result['request_sha256']=hashlib.sha256(raw).hexdigest()
        data=_canon(result)
        if len(data)>MAX_OUTPUT:raise ValueError('Oversize response.')
    except (ValueError,RecursionError,TypeError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L18 closed measurement bounds request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data+b'\n');return 0

if __name__=='__main__':raise SystemExit(main())
