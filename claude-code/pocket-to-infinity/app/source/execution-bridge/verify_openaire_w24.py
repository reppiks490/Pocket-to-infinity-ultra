import json,pathlib,copy
from universe_rest import execute,validate
from pocket_executor import Refused,ProviderError
c=json.loads(pathlib.Path('OPENAIRE_W24_PY.json').read_text());route,a=c['route'],c['args'];r=c['result']['records']['record'];raw={'header':{'numFound':1,'page':1,'pageSize':1},'results':[{'id':r['graph_id'],'mainTitle':r['title'],'publicationDate':r['publication_date'],'type':r['type'],'pids':[{'scheme':'doi','value':a['doi']}],'bestAccessRight':{'label':r['provider_access_label']}}]}
negative=[]
for key,value in [('pids',[{'scheme':'pmid','value':a['doi']}]),('publicationDate','2023-02-30'),('mainTitle',''),('type','other-but-invalid'),('id','https://example.com/')]:
 b=copy.deepcopy(raw);b['results'][0][key]=value;negative.append(b)
for key,value in [('numFound',2),('page',True),('pageSize',2)]:
 b=copy.deepcopy(raw);b['header'][key]=value;negative.append(b)
invalid=[{'doi':'https://doi.org/10.1038/s41586-023-06221-2'},{'doi':'10.1038/../x'},{'doi':'10.1038/x OR y'},{'doi':'x'},{**a,'page':2}]
for x in invalid:
 try:validate(route,x);raise AssertionError('invalid request')
 except Refused:pass
assert execute(route,validate(route,a),fetch=lambda *_:raw)==c['result']
empty={'header':{'numFound':0,'page':1,'pageSize':1},'results':[]};result=execute(route,validate(route,a),fetch=lambda *_:empty);assert result['records']['found'] is False and result['records']['record'] is None
for b in negative:
 try:execute(route,validate(route,a),fetch=lambda *_:b);raise AssertionError('invalid source')
 except ProviderError:pass
pathlib.Path('OPENAIRE_W24_FIXTURES.json').write_text(json.dumps({'case':c,'raw':raw,'negative':negative,'invalid':invalid,'empty':empty,'empty_result':result},indent=2));print('2 source projection fixtures, 8 malformed source refusals, 5 invalid inputs')
