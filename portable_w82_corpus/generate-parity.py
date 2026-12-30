import random,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from retrieval_pack import compute
r=random.Random(20261230);cases=[]
def add(route,args):
    cases.append(['corpus.'+route,args,compute('corpus.'+route,args)])
vocab=['red','blue','leaf','lamp','shelf','café','cafe\u0301','東京','bolt','box','alpha','studio']
for i in range(100):
    ids=['d3','d1','d4','d2']; docs=[{'id':j,'text':'. '.join(' '.join(r.choices(vocab,k=r.randrange(2,9))) for _ in range(3))+'!'} for j in ids]
    docs[0]['text']='🌿 red leaf. '+docs[0]['text']
    query='red leaf'; limit=r.randrange(1,5);rank=ids.copy();r.shuffle(rank)
    passages=[{'id':'d3','start':2,'end':10,'quote':'red leaf'}]
    assert docs[0]['text'][2:10]=='red leaf'
    for route in ['bm25','tfidf_cosine','minimum_cover']:
        add(route,{'documents':docs,'query':query,'limit':limit})
    add('boolean_filter',{'documents':docs,'include_all':'red','include_any':'leaf blue','exclude':'studio'})
    add('phrase_concordance',{'documents':docs,'query':query,'radius':r.randrange(0,4),'limit':limit})
    add('sentence_evidence',{'documents':docs,'query':query,'ranking':rank,'limit':limit})
    add('verify_excerpts',{'documents':docs,'passages':passages})
    add('context_budget',{'documents':docs,'passages':passages+passages,'budget':r.randrange(1,20)})
    add('token_windows',{'documents':docs,'window':5,'overlap':2,'limit':limit})
    add('duplicate_clusters',{'documents':docs,'threshold':.2})
    add('rank_fusion',{'rankings':[ids,rank],'k':r.randrange(1,20),'limit':limit})
    add('evaluate_ranking',{'ranking':rank,'judgments':[{'id':j,'grade':r.randrange(0,5)} for j in ids],'k':limit})
    add('collocations',{'documents':docs,'minimum_count':1,'limit':limit})
    add('feedback_terms',{'documents':docs,'query':query,'seeds':[ids[0],ids[1]],'limit':limit})
    add('term_statistics',{'documents':docs,'query':'red leaf absent'})
# Independent exact known-output source checks, not just Python-as-oracle.
docs=[{'id':'B','text':'red leaf red.'},{'id':'A','text':'Blue. red leaf.'}]
s=compute('corpus.term_statistics',{'documents':docs,'query':'red leaf absent'})
assert s=={'documents':2,'total_tokens':6,'terms':[{'term':'red','occurrences':3,'documents':2},{'term':'leaf','occurrences':2,'documents':2},{'term':'absent','occurrences':0,'documents':0}]}
assert compute('corpus.boolean_filter',{'documents':docs,'include_all':'red leaf','include_any':'','exclude':'blue'})=={'ranking':['B']}
hits=compute('corpus.phrase_concordance',{'documents':docs,'query':'red leaf','radius':0,'limit':4})
assert [(x['id'],x['start'],x['end'],x['quote']) for x in hits['hits']]==[('A',6,14,'red leaf'),('B',0,8,'red leaf')]
ps=[{k:h[k] for k in ('id','start','end','quote')} for h in hits['hits']]
assert compute('corpus.verify_excerpts',{'documents':docs,'passages':ps})=={'checks':[{'index':0,'valid':True},{'index':1,'valid':True}],'all_valid':True,'count':2}
assert compute('corpus.context_budget',{'documents':docs,'passages':ps+ps,'budget':8})=={'passages':ps[:1],'used_characters':8,'remaining':0,'skipped_indices':[1,2,3]}
with open(sys.argv[1],'w') as f:json.dump(cases,f,ensure_ascii=False,allow_nan=False)
print('independent synthetic parity',len(cases),'five hand-checked outcomes')
