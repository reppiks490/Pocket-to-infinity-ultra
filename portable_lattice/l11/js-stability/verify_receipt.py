"""Independent structural readback of recorded cross-language evidence."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(ok):
    if not ok:raise ValueError('Parity evidence mismatch')
raw=(ROOT/'parity.expected.json').read_bytes()
r=json.loads(raw);cases=r['cases']
need(len(cases)==160 and len({c['id'] for c in cases})==160)
groups={g:[c for c in cases if c['group']==g] for g in ('fixed','generated','negative')}
need([len(groups[g]) for g in groups]==[11,128,21])
need(len({c['input_sha256'] for c in groups['generated']})==128)
for c in groups['fixed']+groups['generated']:
    need(c['passed'] and c['exact_match'] and c['node_exit']==0 and c['node_stdout_sha256']==c['python_stdout_sha256'])
for c in groups['negative']:
    need(c['passed'] and c['node_exit']==c['python_exit']==2 and c['node_stdout_bytes']==0 and c['node_stderr_sha256']==sha(b'{"error":"INVALID_STABILITY_REQUEST"}\n'))
need(sum(c['independent_group_checks'] for c in groups['fixed']+groups['generated'])==1813)
need(r['counts']=={'failed':0,'fixed':11,'generated':128,'independent_group_checks':1813,'negative':21,'node_cli_invocations':160,'passed':160})
print(json.dumps({'status':'PASS','recorded_cases':160,'positive_exact_matches':139,'distinct_generated_pairs':128,'negative_matching_refusals':21,
 'independent_group_instance_checks':1813,'parity_receipt_sha256':sha(raw),'scope':'recorded evidence structure only'},sort_keys=True,separators=(',',':')))
