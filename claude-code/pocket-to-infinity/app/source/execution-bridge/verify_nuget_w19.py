import json,pathlib,copy
from universe_rest import execute,validate
from pocket_executor import Refused,ProviderError
c=json.loads(pathlib.Path('NUGET_W19_PY.json').read_text());a=c['args'];route=c['route'];s='https://api.nuget.org/v3/index.json';v=c['result']['source_url'];base={'version':'3.0.0','resources':[{'@type':'PackageBaseAddress/3.0.0','@id':'https://api.nuget.org/v3-flatcontainer/'}]};raw={'versions':c['result']['records']['versions']};expected=copy.deepcopy(c['result']);expected['records'].update({'version_count':5,'truncated':False});bad_service=[{'version':'2.0.0','resources':base['resources']},{**base,'resources':[]},{**base,'resources':[{'@type':'PackageBaseAddress/3.0.0','@id':'https://example.com/'}]},{**base,'resources':base['resources']*2}];bad_results=[{'versions':[]},{'versions':['1.2.3','1.2.3']},{'versions':['https://example.com']},{'versions':[True]},{'versions':['1.2.3+build']}];invalid=[{**a,'package':'../evil'},{**a,'package':'https://example.com'},{**a,'package':'NEWTONSOFT.JSON'},{**a,'limit':26},{**a,'url':'https://example.com'}]
for x in invalid:
 try:validate(route,x);raise AssertionError('invalid request accepted')
 except Refused:pass
calls=[]
def f(service,record):
 def inner(url,_):calls.append(url);assert url in (s,v);return service if url==s else record
 return inner
assert execute(route,validate(route,a),fetch=f(base,raw))==expected and calls==[s,v]
for x in bad_service:
 calls.clear()
 try:execute(route,validate(route,a),fetch=f(x,raw));raise AssertionError('invalid discovery accepted')
 except ProviderError:assert calls==[s]
for x in bad_results:
 calls.clear()
 try:execute(route,validate(route,a),fetch=f(base,x));raise AssertionError('invalid version response accepted')
 except ProviderError:assert calls==[s,v]
pathlib.Path('NUGET_W19_FIXTURES.json').write_text(json.dumps({'case':c,'service':base,'raw':raw,'expected':expected,'bad_service':bad_service,'bad_results':bad_results,'invalid':invalid},indent=2));print('1 derived fixture success, 4 service refusals without second request, 5 version refusals, 5 input refusals')
