import json,hashlib,base64
from pathlib import Path
from collections import Counter
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()
m=json.loads(Path('delta-sources.json').read_text());root=Path('receipts')
raw=(root/'first-index.json').read_bytes();assert sha(raw)==m['previous']['sha256'];prior=json.loads(raw)
pkg=base64.b64decode((root/'package.b64').read_bytes().strip(),validate=True);assert sha(pkg)==m['package']['sha256']
# This index verifies receipt bytes; it is not a fresh execution of the target.
ids=set();duplicate=[];unknown=0;entries=[]
prior_case_ids={c.get('id') for e in prior['entries'] for c in e.get('caseIndex',[]) if c.get('id')}
for e in m['receipts']:
 raw=(root/f"{e['pr']}.json").read_bytes();assert sha(raw)==e['sha256'];r=json.loads(raw);pr=e['pr']
 x={**e,'target':r.get('target_commit') or r.get('targetCommit') or r.get('target') or r.get('targets') or r.get('base'), 'host':r.get('node') or r.get('python'),'cases':[]}
 if pr==182:
  assert r['sha256']==m['package']['sha256'] and r['members']==12 and r['crc_ok'] and r['all_hashes_match'] and r['altered_bytes_negative_control'] and all(x['byte_identical'] for x in r['replays'])
  x['package_replays']=r['replays'];entries.append(x);continue
 cs=r.get('cases',r.get('results',[]));assert isinstance(cs,list)
 for c in cs:
  cid=c.get('id',c.get('caseId'));assert cid
  ok=c.get('pass_',c.get('pass',c.get('result')=='PASS'))
  exp=c.get('expected')
  refusal=exp=='refused' or isinstance(exp,dict) and 'refused' in exp or (pr,cid) in [(157,'inconsistent-child-mean'),(159,'explicit-offset-not-accepted-by-UTC-only-target'),(178,'raw-audio-sample-rate-outside-target-contract')]
  if pr==152:status='MEASURED' if c['maxAbsOutputDifference']<=1.12e-16 else 'FAIL'
  elif c.get('result')=='NOT_RUN':status='NOT_RUN'
  elif not ok:status='FAIL'
  elif pr==179:status='REPLAY_REFUSAL' if refusal else 'REPLAY_MATCH'
  elif pr==177:status='STATIC_REPEAT' if cid=='opaque-outline-vs-bg' else 'STATIC_CHECK'
  elif pr==173 and cid in ('intermediate-cap','blank-versus-zero'):status='CONTRACT_DISTINCTION'
  elif pr in (171,176) and c.get('scope','').startswith(('restricted recognizer','independent metadata')):status='REFERENCE_REFUSAL'
  else:status='REFUSED_AS_EXPECTED' if refusal else 'PASS'
  # A digest of a full embedded argument is available only when receipt includes it;
  # partial values and reconstructed identifiers are not asserted as exact identity.
  inp=None
  if 'args' in c:inp=c['args']
  elif 'input' in c and isinstance(c['input'],dict):inp=c['input']
  elif pr==158 and 'serials' in c:inp={'serials':c['serials'],'system':c['system']}
  elif pr==153 and 'inputs' in c:inp={'route':c['route'],'inputs':c['inputs']} # fixture vector, route
  # Multi-target composition inputs may be subset of target invocation; receipt identity only.
  digest=sha(canonical(inp)) if inp is not None else None
  if digest is None:unknown+=1
  target=x['target'];key=(canonical(target),digest,cid) if target and digest and status not in ('REPLAY_MATCH','REPLAY_REFUSAL','STATIC_CHECK','STATIC_REPEAT') else None
  if key:
   if key in ids:duplicate.append([cid,digest])
   ids.add(key)
  x['cases'].append(dict(id=cid,outcome=status,input_digest=digest,prior_case_id_seen=cid in prior_case_ids))
 x['counts']=dict(Counter(c['outcome'] for c in x['cases']));assert not x['counts'].get('FAIL')
 entries.append(x)
assert not duplicate and len(entries)==18
# Mutated bytes cannot satisfy manifest hash.
assert sha((root/'152.json').read_bytes()+b' ')!=m['receipts'][0]['sha256']
print(json.dumps(dict(base=m['base'],previous_index_sha256=m['previous']['sha256'],receipt_files_verified=len(entries),package_bytes_hash_verified=True,duplicate_exact_delta_identity=duplicate,unknown_input_digest_cases=unknown,unavailable=m['unavailable'],policy='No unique-test total: first-cycle reused case IDs, host replays, static, and no-input records distinct. Input digest identifies only embedded argument/vector; full target invocation may be partial. Exact bytes and recorded status are not deployment proof.',next=['S17 authorized actual renderer still unavailable; do not bypass','S18 compare S02/S03/S09/S12 remaining approved JS/Python alternates','S05 weighted variance/quantile target still not identified','S04 unsupported unit aliases and S07 native wall time remain unverified','S19 preserve only new safe package/checkpoint'],entries=entries),indent=2))
