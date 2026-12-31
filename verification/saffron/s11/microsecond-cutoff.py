import json,hashlib,sys,copy
from pathlib import Path
from datacite_receipt import check,Refusal
def fixture():
 return dict(expected_doi='10.99999/S11-SYNTHETIC',request_url='https://api.datacite.org/dois/10.99999/s11-synthetic',retrieved_at='2024-03-01T00:00:00.000001Z',http_status=200,content_type='application/vnd.api+json',response={'data':{'id':'10.99999/s11-synthetic','type':'dois','attributes':{'doi':'10.99999/S11-SYNTHETIC','types':{'resourceTypeGeneral':'Dataset'},'metadataVersion':2147483647,'state':'findable','created':'2024-02-29T23:59:59.999999Z','registered':'2024-03-01T00:00:00Z','updated':'2024-03-01T00:00:00.000001Z'}}})
cases=[]
def evaluate(id,mut,want):
 q=fixture();mut(q,q['response']['data']['attributes'])
 try:
  r=check(q);actual={k:r[k] for k in ('status','created','registered','updated','retrieved_at','metadata_version','transport_authenticated','historical_availability_verified','doi_existence_verified','linked_dataset_rights','dataset_content_version')}
 except Refusal as e:actual={'refused':str(e)}
 cases.append(dict(id=id,input=q,expected=want,actual=actual,pass_=actual==want))
valid=dict(status='receipt_consistent',created='2024-02-29T23:59:59.999999Z',registered='2024-03-01T00:00:00.000000Z',updated='2024-03-01T00:00:00.000001Z',retrieved_at='2024-03-01T00:00:00.000001Z',metadata_version=2147483647,transport_authenticated=False,historical_availability_verified=False,doi_existence_verified=False,linked_dataset_rights='unknown',dataset_content_version='not_collected')
evaluate('exact-cutoff-leap-microsecond',lambda q,a:None,valid)
evaluate('one-microsecond-after-cutoff',lambda q,a:q.update(retrieved_at='2024-03-01T00:00:00Z'),dict(refused='metadata_after_retrieval'))
evaluate('registered-microsecond-after-update',lambda q,a:a.update(registered='2024-03-01T00:00:00.000002Z'),dict(refused='metadata_chronology'))
evaluate('century-nonleap',lambda q,a:a.update(created='1900-02-29T00:00:00Z'),dict(refused='utc_timestamp'))
evaluate('earliest-representable-year',lambda q,a:a.update(created='0001-01-01T00:00:00Z'),{**valid,'created':'0001-01-01T00:00:00.000000Z'})
# A weaker seconds-truncating policy would incorrectly admit the second case.
assert cases[1]['input']['retrieved_at'][:19]==cases[1]['input']['response']['data']['attributes']['updated'][:19]
print(json.dumps(dict(target_commit='83303f4eb1a165170e43f4a54a59eb66f258da96',target_sha256=hashlib.sha256(Path('datacite_receipt.py').read_bytes()).hexdigest(),python=sys.version,scope='caller-supplied synthetic receipts only, no external request or authenticity proof',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
