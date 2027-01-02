"""Independent readback of schema-specific recorded evidence, no native execution."""
import hashlib
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent
def need(ok):
    if not ok:raise ValueError('Native schema evidence mismatch.')
sha=lambda b:hashlib.sha256(b).hexdigest()
def valid_hash(s):return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None

def verify():
    raw=(ROOT/'receipt.expected.json').read_bytes()
    r=json.loads(raw);cases=r['cases']
    need(r['native_commit']=='cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6' and r['original_l01_commit']=='36343da22e40c3eb5b13bd2c89aeeb21576b4e20')
    need(len(cases)==170 and len({c['id'] for c in cases})==170)
    groups={g:[c for c in cases if c['group']==g] for g in ('fixed','generated','negative')}
    need([len(groups[g]) for g in ('fixed','generated','negative')]==[16,128,26])
    need({c['id'] for c in groups['generated']}=={f'generated-{i:03d}' for i in range(128)})
    need(len({c['input_sha256'] for c in groups['generated']})>=100)
    for c in cases:
        need(c['passed'] and valid_hash(c['input_sha256']) and c['input_bytes']>0)
        if c['group']=='negative':
            need(c['original_refused'] and c['native_exit_code']==1 and c['native_stdout_bytes']==0 and c['generic_native_refusal'])
            need(c['native_stderr_sha256']==sha(b'Local data operation refused\n'))
        else:
            need(c['native_exit_code']==0 and c['stderr_sha256']==sha(b'') and c['native_matches_oracle'] and c['original_matches_oracle'] and c['original_decode_matches_independent'])
            need(valid_hash(c['native_semantic_sha256']) and c['native_semantic_sha256']==c['oracle_semantic_sha256']==c['original_semantic_sha256'])
            need(valid_hash(c['native_stdout_sha256']))
    need(next(c['input_bytes'] for c in cases if c['id']=='exact-byte-bound')==1048576)
    need(next(c['input_bytes'] for c in cases if c['id']=='oversize')==1048577)
    need(r['counts']=={'failed':0,'fixed':16,'generated':128,'native_cli_invocations':170,'negative':26,'passed':170})
    return {'scope':'recorded evidence structural readback only; native not executed','cases_verified':170,'positive_semantic_matches':144,
            'generated_cases':128,'distinct_generated_input_hashes':len({c['input_sha256'] for c in groups['generated']}),
            'matching_refusals':26,'new_unittest_methods':0,'receipt_sha256':sha(raw)}

if __name__=='__main__':print(json.dumps(verify(),sort_keys=True,separators=(',',':')))
