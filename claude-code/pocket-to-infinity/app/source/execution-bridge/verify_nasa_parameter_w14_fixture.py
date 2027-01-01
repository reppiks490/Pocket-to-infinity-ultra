import json,pathlib
from universe_rest import execute,validate
from pocket_executor import ProviderError,Refused
p=json.loads(pathlib.Path('NASA_PARAMETER_W14_PY.json').read_text());f=json.loads(pathlib.Path('NASA_PARAMETER_W14_FIXTURE.json').read_text());route='nasa_power.daily_parameters';a=p['args']
calls=[]
def fetch(u,t):
 calls.append(u);assert u==p['result']['source_url'];return f
assert execute(route,validate(route,a),fetch=fetch)==p['result']
for data in ({}, {'T2M':{**f['T2M'],'community':'AG'}},{'T2M':{**f['T2M'],'temporal':'MONTHLY'}},{'T2M':{**f['T2M'],'units':None}}):
 try:execute(route,validate(route,a),fetch=lambda *_:data);raise AssertionError('expected provider error')
 except ProviderError:pass
for bad in ({'community':'INVALID','parameter':'T2M'},{'community':'RE','parameter':'abc'},{'community':'RE','parameter':'T2M,T2M'},{'community':'RE','parameter':'T2M','extra':'x'}):
 try:validate(route,bad);raise AssertionError('expected refusal')
 except Refused:pass
assert len(calls)==1
print('NASA recorded source fixture exact positive, four bad source identities, four invalid inputs')
