"""Independent structural readback of actual recorded parity evidence."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def need(ok):
    if not ok:raise ValueError('Lineage parity evidence mismatch')
raw=(ROOT/'parity.expected.json').read_bytes()
r=json.loads(raw);cases=r['cases']
need(len(cases)==171 and len({c['id'] for c in cases})==171)
groups={g:[c for c in cases if c['group']==g] for g in ('fixed','generated','negative')}
need([len(groups[g]) for g in groups]==[11,128,32])
need(len({c['input_sha256'] for c in groups['generated']})==128)
for c in groups['fixed']+groups['generated']:
    need(c['passed'] and c['exact_match'] and c['node_exit']==0 and c['node_stdout_sha256']==c['python_stdout_sha256'])
for c in groups['negative']:
    need(c['passed'] and c['node_exit']==c['python_exit']==2 and c['node_stdout_bytes']==c['python_stdout_bytes']==0 and c['node_stderr_sha256']==c['python_stderr_sha256'])
need(sum(c['independent_shortest_paths'] for c in groups['fixed']+groups['generated'])==779)
need(sum(c['independent_witness_nodes'] for c in groups['fixed']+groups['generated'])==51705)
need(r['counts']=={'failed':0,'fixed':11,'generated':128,'independent_shortest_paths':779,'independent_witness_nodes':51705,'negative':32,'node_cli_invocations':171,'passed':171})
print(json.dumps({'status':'PASS','recorded_cases':171,'positive_exact_matches':139,'distinct_generated_requests':128,'negative_exact_refusals':32,
 'independent_shortest_paths':779,'independent_witness_nodes':51705,'parity_receipt_sha256':hashlib.sha256(raw).hexdigest(),
 'scope':'recorded evidence structure only'},sort_keys=True,separators=(',',':')))
