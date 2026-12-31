import json,hashlib,sys,unicodedata
from pathlib import Path
from crosswalk import audit
NFC='é';NFD='e\u0301';assert NFC!=NFD and unicodedata.normalize('NFC',NFD)==NFC
def sp(s,t,e,ver='v2'):
 return dict(source_vocab=s,target_vocab=t,selected_version=ver,cardinality='one_to_one',edges=[dict(source=a,target=b,version=v) for a,b,v in e])
cases=[]
def run(id,s,expected,keys):
 try:r=audit(s);actual={k:r[k] for k in keys}
 except ValueError as e:actual={'refused':str(e)}
 cases.append(dict(id=id,args=s,expected=expected,actual=actual,pass_=actual==expected))
spec=sp([NFC,NFD,'👩\u200d🔬','東京','שלום'],['A','B','C','D','E'],[(NFC,'A','v2'),(NFD,'B','v2'),('👩\u200d🔬','C','v2'),('東京','D','v2'),('שלום','E','v2'),(NFC,'B','v1'),(NFD,'A','v1'),('👩\u200d🔬','C','v1'),('東京','D','v1'),('שלום','E','v1')])
expected=dict(valid=True,version_differences=[dict(version='v1',source=NFD,other_targets=['A'],selected_targets=['B']),dict(version='v1',source=NFC,other_targets=['B'],selected_targets=['A'])])
run('literal-unicode-version-swap',spec,expected,['valid','version_differences'])
s=sp([NFC],['A'],[(NFD,'A','v2')]);r=audit(s)
expected=dict(valid=False,unmapped=[NFC],unknown=[dict(source=NFD,target='A',count=1,unknown_source=True,unknown_target=False)])
actual=dict(valid=r['valid'],unmapped=r['selected']['unmapped_sources'],unknown=r['selected']['unknown_edges'])
cases.append(dict(id='canonically-equivalent-not-an-explicit-edge',args=s,expected=expected,actual=actual,pass_=expected==actual))
# Version identifiers themselves are literal, not Unicode-normalized.
run('version-name-exact',sp(['a'],['b'],[('a','b',NFD)],ver=NFC),dict(valid=False,selected_version_present=False),['valid','selected_version_present'])
for count in [128,129]:
 v='🪴'*count
 run(f'utf8-bound-{count}',sp([v],['a'],[(v,'a','v2')]),dict(valid=True) if count==128 else dict(refused='invalid_string'),['valid'])
assert len({unicodedata.normalize('NFC',q) for q in [NFC,NFD]})==1 # unwanted normalization loses category identity
print(json.dumps(dict(target_commit='6fd3a441282d55a723e9ed238130b552c9013377',target_sha256=hashlib.sha256(Path('crosswalk.py').read_bytes()).hexdigest(),unicode_version=unicodedata.unidata_version,python=sys.version,scope='literal codepoint preservation in chosen categorical mappings only; no translation/grapheme rendering, normalization or inference',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
