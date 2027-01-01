import json,pathlib,copy
from pocket_executor import Executor,ProviderError
from universe_rest import execute,validate
r='treasury.interest_expense_month';a={'date':'2024-09-30'}
d=json.loads(pathlib.Path('TREASURY_INTEREST_W50_FIXTURE.json').read_text())
fixture=execute(r,validate(r,a),fetch=lambda *_:d);assert fixture['records']['row_count']==38
assert fixture['records']['rows'][0]['month_expense_amt']=='30786679673.14' and any(x['month_expense_amt'].startswith('-') for x in fixture['records']['rows'])
for mut in [lambda x:x['data'].pop(),lambda x:x['data'][0].update(record_date='2024-08-31'),lambda x:x['data'][0].update(month_expense_amt=1.2),lambda x:x['data'][0].update(src_line_nbr=x['data'][1]['src_line_nbr']),lambda x:x['meta']['dataTypes'].update(month_expense_amt='STRING'),lambda x:x['meta'].update({'total-pages':2})]:
 b=copy.deepcopy(d);mut(b)
 try:execute(r,a,fetch=lambda *_:b);raise AssertionError('bad data accepted')
 except ProviderError:pass
e=Executor();assert len(e.routes)==895
result=e.run(r,a,'execute');assert result['status']=='EXECUTED',result;assert result['result']==fixture
for b in [{'date':'2024-09-29'},{'date':'2026-12-31'},{'date':'2009-01-31'},{'date':'2024-02-30'},{**a,'limit':1}]:
 q=e.run(r,b,'execute');assert q['status']=='REFUSED' and not q['attempted']
pathlib.Path('TREASURY_INTEREST_W50_PY.json').write_text(json.dumps({'arguments':a,'result':result['result'],'source':'https://fiscaldata.treasury.gov/datasets/interest-expense-debt-outstanding/'},indent=2));print('Actual Treasury interest expense 38 complete source rows, eleven negatives')
