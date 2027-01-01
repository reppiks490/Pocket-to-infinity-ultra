import json,pathlib,copy
from universe_rest import execute,validate
from pocket_executor import Refused,ProviderError
c=json.loads(pathlib.Path('MSPD_W25_PY.json').read_text());route,a=c['route'],c['args'];result=c['result'];r=result['records'];keys=['record_date','security_type_desc','security_class_desc','debt_held_public_mil_amt','intragov_hold_mil_amt'];raw={'data':r['rows'],'meta':{'total-count':r['row_count'],'dataTypes':dict(zip(keys,['DATE','STRING','STRING','CURRENCY0','CURRENCY0']))}};neg=[]
for key,val in [('record_date','2025-02-28'),('debt_held_public_mil_amt',10),('intragov_hold_mil_amt','NaN'),('security_class_desc','')]:
 b=copy.deepcopy(raw);b['data'][0][key]=val;neg.append(b)
b=copy.deepcopy(raw);b['data'][1]=b['data'][0];neg.append(b);b=copy.deepcopy(raw);b['meta']['total-count']+=1;neg.append(b);b=copy.deepcopy(raw);b['meta']['dataTypes']['debt_held_public_mil_amt']='STRING';neg.append(b)
invalid=[{'date':'2025-01-30'},{'date':'2025-02-30'},{'date':'2000-01-31'},{'date':'2099-01-31'},{**a,'page':2}]
for v in invalid:
 try:validate(route,v);raise AssertionError('invalid')
 except Refused:pass
assert execute(route,validate(route,a),fetch=lambda *_:raw)==result
for b in neg:
 try:execute(route,validate(route,a),fetch=lambda *_:b);raise AssertionError('bad source')
 except ProviderError:pass
pathlib.Path('MSPD_W25_FIXTURES.json').write_text(json.dumps({'case':c,'raw':raw,'negative':neg,'invalid':invalid},indent=2));print('1 exact projected fixture, 7 malformed source refusals, 5 invalid inputs')
