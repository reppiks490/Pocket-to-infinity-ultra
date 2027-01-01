import pathlib,json,copy
from pocket_executor import Executor,ProviderError
from universe_rest import execute,validate
r='crossref.deposited_reference_dois';a={'doi':'10.1038/nature14539'}
raw=json.loads(pathlib.Path('../../scholarly-w57/crossref.json').read_text())['message']
d={'message':{'DOI':raw['DOI'],'reference-count':raw['reference-count'],'reference':[{'DOI':x['DOI']} if 'DOI'in x else {} for x in raw['reference']]}}
pathlib.Path('CROSSREF_REFS_W57_FIXTURE.json').write_text(json.dumps(d,indent=2))
expected=execute(r,validate(r,a),fetch=lambda *_:d)
assert expected['records']['deposited_rows']==103 and expected['records']['unique_doi_count']==37 and expected['records']['missing_doi_rows']==66
for mut in [lambda b:b['message'].update(DOI='10.1234/incorrect'),lambda b:b['message'].update({'reference-count':-1}),lambda b:b['message'].update(reference=[1]),lambda b:b['message'].update(reference=[{}]*501)]:
 b=copy.deepcopy(d);mut(b)
 try:execute(r,a,fetch=lambda *_:b);raise AssertionError('wrong source accepted')
 except ProviderError:pass
b=copy.deepcopy(d);b['message']['reference']=[{'DOI':'10.1234/X'},{'DOI':'10.1234/x'},{'DOI':'invalid'},{}]
v=execute(r,a,fetch=lambda *_:b)['records'];assert v['duplicate_doi_rows']==1 and v['invalid_doi_rows']==1 and v['missing_doi_rows']==1 and v['unique_doi_count']==1
e=Executor();assert len(e.routes)==937
q=e.run(r,a,'execute');assert q['status']=='EXECUTED',q;assert q['result']==expected
for x in [{},{'doi':'https://example.com'},{'doi':a['doi'],'extra':1}]:
 v=e.run(r,x,'execute');assert v['status']=='REFUSED' and not v['attempted']
pathlib.Path('CROSSREF_REFS_W57_PY.json').write_text(json.dumps({'arguments':a,'result':q['result']},indent=2));print('Actual 37 deposited DOI edges, 66 without DOI; 7 refused and 1 identity control')
