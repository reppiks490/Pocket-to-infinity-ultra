"""Advisory stability of explicitly supplied alternative search queries.
No alternate generation, translation, permission, catalog or dispatch.
Agreement is on an ID in the supplied snapshot, not meaning or accuracy.
"""
import hashlib,json
import intent_retrieval as intent
import intent_prefix as prefix
MAX_QUERIES=32

def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')).hexdigest()

def compare(queries,descriptors,*,k=10,prefix_review=False):
    if type(queries) not in (tuple,list) or not 2<=len(queries)<=MAX_QUERIES or type(prefix_review) is not bool:
        raise ValueError('bounded explicit alternative queries and mode required')
    # Validate every query before preparing the snapshot; do not silently
    # drop malformed alternatives. Duplicate byte spellings are not trials.
    for query in queries:intent._query(query,k)
    if len(set(queries))!=len(queries):raise ValueError('duplicate query spelling')
    index=prefix.prepare_prefix(descriptors) if prefix_review else intent.prepare(descriptors)
    rows=[];suggestions=set();abstentions=0
    for q in queries:
        result=index.rank(q,k=k)
        selected=result['suggested_id']
        if result['status']!='DISCOVERY_ONLY' or selected is None:
            selected=None;abstentions+=1
        else:suggestions.add(selected)
        rows.append({'query_sha256':hashlib.sha256(q.encode('utf-8')).hexdigest(),
                     'status':result['status'],'suggested_id':selected,
                     'result_sha256':digest(result)})
    status='ABSTENTION' if abstentions else 'DISAGREEMENT' if len(suggestions)!=1 else 'CONSISTENT_ADVISORY_DISCOVERY'
    return {'status':status,'consistent_descriptor_id':next(iter(suggestions)) if status=='CONSISTENT_ADVISORY_DISCOVERY' else None,
            'distinct_suggestions':len(suggestions),'abstentions':abstentions,'query_count':len(queries),
            'normalized_spellings':len({intent.norm(q) for q in queries}),
            'query_sequence_sha256':digest({'queries':list(queries),'k':k,'prefix_review':prefix_review}),
            'snapshot_sha256':index.snapshot_sha256,'observations':rows,
            'scope':'explicit_query_variants_supplied_snapshot_only',
            'semantic_equivalence_verified':False,'invocation_authorized':False}
