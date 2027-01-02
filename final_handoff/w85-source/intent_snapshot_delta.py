"""Advisory ranking evidence over two explicitly supplied descriptor snapshots.
Same storage ID does not prove the same name, metadata, or route. No remap.
"""
import hashlib
import intent_retrieval as intent
import intent_prefix as prefix
from intent_stability import digest,MAX_QUERIES
CLASSES=('ABSTENTION_RESULT_MATCHED','ABSTENTION_RESULT_CHANGED','NEW_ADVISORY_SUGGESTION','LOST_ADVISORY_SUGGESTION',
         'SAME_NAME_DIFFERENT_ID','DIFFERENT_ID_AND_NAME','SAME_ID_NAME_CHANGED','SAME_ID_METADATA_CHANGED',
         'SAME_DESCRIPTOR_RESULT_MATCHED','SAME_DESCRIPTOR_RESULT_CHANGED')

def row_digest(r):
    return digest({'id':r.idx,'name':r.name,'aliases':sorted(r.aliases),'description':r.description,'state':r.state})

def compare(queries,before,after,*,k=10,prefix_review=False):
    if type(queries) not in (list,tuple) or not 1<=len(queries)<=MAX_QUERIES or type(prefix_review) is not bool:
        raise ValueError('bounded explicit query list and mode required')
    for q in queries:intent._query(q,k)
    if len(set(queries))!=len(queries):raise ValueError('duplicate query spelling')
    old,new=intent.prepare(before),intent.prepare(after)
    a={r.idx:(r.name,row_digest(r)) for r in old._rows}
    b={r.idx:(r.name,row_digest(r)) for r in new._rows}
    oi,ni=old,new
    if prefix_review:
        oi=prefix.PreparedPrefixDiscovery(old,tuple(sorted(old._postings)))
        ni=prefix.PreparedPrefixDiscovery(new,tuple(sorted(new._postings)))
    counts=dict.fromkeys(CLASSES,0);out=[]
    for q in queries:
        x,y=oi.rank(q,k=k),ni.rank(q,k=k)
        u,v=x['suggested_id'],y['suggested_id']
        # Bound each exact result and descriptor, not just rank/ID.
        xd,yd=digest(x),digest(y)
        same=xd==yd
        if u is None and v is None:label='ABSTENTION_RESULT_MATCHED' if same else 'ABSTENTION_RESULT_CHANGED'
        elif u is None:label='NEW_ADVISORY_SUGGESTION'
        elif v is None:label='LOST_ADVISORY_SUGGESTION'
        elif u!=v:label='SAME_NAME_DIFFERENT_ID' if a[u][0]==b[v][0] else 'DIFFERENT_ID_AND_NAME'
        elif a[u][0]!=b[v][0]:label='SAME_ID_NAME_CHANGED'
        elif a[u][1]!=b[v][1]:label='SAME_ID_METADATA_CHANGED'
        else:label='SAME_DESCRIPTOR_RESULT_MATCHED' if same else 'SAME_DESCRIPTOR_RESULT_CHANGED'
        counts[label]+=1
        out.append({'query_sha256':hashlib.sha256(q.encode('utf-8')).hexdigest(),'classification':label,
                    'before_status':x['status'],'after_status':y['status'],
                    'before_result_sha256':xd,'after_result_sha256':yd,
                    'before_suggested_id':u,'after_suggested_id':v,
                    'before_descriptor_sha256':None if u is None else a[u][1],
                    'after_descriptor_sha256':None if v is None else b[v][1]})
    return {'scope':'two_supplied_advisory_descriptor_snapshots_only','before_snapshot_sha256':old.snapshot_sha256,
            'after_snapshot_sha256':new.snapshot_sha256,'snapshot_changed':old.snapshot_sha256!=new.snapshot_sha256,
            'query_sequence_sha256':digest({'queries':list(queries),'k':k,'prefix_review':prefix_review}),
            'query_count':len(queries),'counts':counts,'observations':out,'chronology_authenticated':False,
            'source_authenticity_verified':False,'automatic_remap_authorized':False,'invocation_authorized':False}
