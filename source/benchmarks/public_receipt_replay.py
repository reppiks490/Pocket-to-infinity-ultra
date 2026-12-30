"""Retrospective public receipt only: no live provider call, no freshness claim."""
from pathlib import Path
import json,hashlib
from pocket_executor import Executor,digest
from routing import recommendation
p=Path(__file__).resolve().parents[1]/'p09-live-npm-receipt.json'
raw=p.read_bytes();r=json.loads(raw);args={'package':'lodash'}
assert r['route']=='npm.latest' and r['status']=='EXECUTED' and r['input_sha256']==digest(args) and r['result_sha256']==digest(r['result'])
assert all(r[k] is False for k in ('production_write_authorized','paid_call_authorized','trading_authorized'))
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('no network')))
rec=recommendation(e,'Find npm latest version',{'route_arguments':args});assert rec['status']=='PUBLIC_READ_NOT_SELECTED'
license_args={'expression':r['result']['records']['license'],'allowed':['MIT'],'denied':['GPL-3.0-only']}
local=e.run('dev.license_policy',license_args,'execute');assert local['result']['decision']=='ALLOW'
print(json.dumps({'evidence':'PRIOR_PUBLIC_RECEIPT_REPLAY_NOT_FRESH','source_sha256':hashlib.sha256(raw).hexdigest(),'input_digest_verified':True,'result_digest_verified':True,'source_route':r['route'],'source_result':r['result'],'freshness_proven':False,'provider_reexecuted':False,'local_policy_inputs':license_args,'local_policy_receipt':local,'license_scope':'caller supplied policy only, not legal advice'},indent=2))
