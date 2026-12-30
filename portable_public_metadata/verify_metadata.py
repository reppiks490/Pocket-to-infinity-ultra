"""Offline projection and bounded request tests; does not access any provider."""
from pathlib import Path
import json,sys
from urllib.error import HTTPError
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from public_metadata import *
checks=0
def rejected(fn):
    global checks
    try:fn()
    except (ValueError,TypeError,KeyError,UnicodeError):checks+=1;return
    raise AssertionError('expected refusal')
def check(ok):
    global checks
    assert ok;checks+=1
Y='culture.prize_year_metadata';O='culture.met_object_metadata';D='culture.met_departments';S='culture.met_title_ids'
check(url_for(Y,{'year':2020})=='https://api.nobelprize.org/2.1/nobelPrizes?nobelPrizeYear=2020&limit=6')
check(url_for(O,{'object_id':437133})=='https://collectionapi.metmuseum.org/public/collection/v1/objects/437133')
check(url_for(D,{})=='https://collectionapi.metmuseum.org/public/collection/v1/departments')
check(url_for(S,{'title_query':"Sun flowers",'limit':3})=='https://collectionapi.metmuseum.org/public/collection/v1.1/search?q=Sun+flowers&title=true&offset=0&limit=3')
for route,args in [(Y,{'year':True}),(Y,{'year':1899}),(Y,{'year':2027}),(Y,{'year':2020,'limit':100}), (O,{'object_id':0}),(O,{'object_id':'437133'}),(O,{'object_id':20000001}),(D,{'url':'anything'}),(S,{'title_query':'','limit':1}),(S,{'title_query':'*','limit':1}),(S,{'title_query':'sun','limit':11}),(S,{'title_query':'sun','limit':True}),(S,{'title_query':' sun','limit':2}),(S,{'title_query':'sun','limit':2,'offset':1}),('unknown',{})]:
    rejected(lambda route=route,args=args:url_for(route,args))
nobel={'meta':{'terms':NOBEL_TERMS,'count':2,'offset':0,'limit':6},'nobelPrizes':[{'awardYear':'1916','category':{'en':'Physics'}},{'awardYear':'1916','category':{'en':'Chemistry'},'dateAwarded':None,'laureates':[]}]}
result=project(Y,{'year':1916},nobel)
check(result['entries']==[{'awardYear':'1916','category_en':'Physics','dateAwarded':None,'laureate_count':None},{'awardYear':'1916','category_en':'Chemistry','dateAwarded':None,'laureate_count':0}])
rejected(lambda:project(Y,{'year':1917},nobel))
rejected(lambda:project(Y,{'year':1916},{**nobel,'meta':{**nobel['meta'],'count':6}}))
rejected(lambda:project(Y,{'year':1916},{**nobel,'meta':{**nobel['meta'],'terms':'unverified'}}))
rejected(lambda:project(Y,{'year':1916},{**nobel,'nobelPrizes':[nobel['nobelPrizes'][0]]*2}))
x={'objectID':1,'isPublicDomain':False,'title':'Sample object','department':'Example','objectName':'Vessel','objectDate':'Unknown','medium':'Ceramic','accessionNumber':'X1','primaryImage':'fixture excluded','artistDisplayName':'fixture excluded'}
p=project(O,{'object_id':1},x);check(p['record']=={k:x[k] for k in ['objectID','isPublicDomain','title','department','objectName','objectDate','medium','accessionNumber']})
rejected(lambda:project(O,{'object_id':2},x))
rejected(lambda:project(O,{'object_id':1},{**x,'isPublicDomain':'false'}))
check(project(D,{}, {'departments':[{'departmentId':1,'displayName':'Art'}]})['returned']==1)
rejected(lambda:project(D,{}, {'departments':[{'departmentId':1,'displayName':'Art'}]*2}))
a={'title_query':'Example','limit':3}
check(project(S,a,{'total':10,'objectIDs':[1,2,3]})['may_be_truncated'])
check(project(S,a,{'total':0,'objectIDs':None})['provider_null_ids'])
check(not project(S,a,{'total':0,'objectIDs':[]})['provider_null_ids'])
for j in [{'total':0,'objectIDs':[1]}, {'total':3,'objectIDs':[1,2,2]},{'total':5,'objectIDs':[1,2]},{'total':3,'objectIDs':[1,True,3]},{'total':4,'objectIDs':[1,2,3,4]}]:rejected(lambda j=j:project(S,a,j))
rejected(lambda:strict_json(b'{"x":1,"x":2}'))
rejected(lambda:strict_json(b'{"x":NaN}'))
# An actual provider rejection is not re-attempted in the same session. Mock
# transport here; no access attempt outside the approved live test.
r=Reader()
with patch.object(r.opener,'open',side_effect=HTTPError('https://example.invalid',403,'Forbidden',{},None)) as op:
    rejected(lambda:r.read(D,{}));rejected(lambda:r.read(O,{'object_id':1}));check(op.call_count==1)
r=Reader()
with patch.object(r.opener,'open',side_effect=AssertionError('must not call')) as op:
    rejected(lambda:r.read(S,{'title_query':'x','limit':100}));check(op.call_count==0)
print(json.dumps({'offline_checks':checks,'network_calls':0,'scope':'Input and projection control fixtures; synthetic refusal latch. Live proof is separate.'},indent=2))
