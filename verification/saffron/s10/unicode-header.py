import json,copy,hashlib,sys,unicodedata
from pathlib import Path
from header_paths import header_paths,restore_headers
cases=[]
rows=[['é',None,'e\u0301',None,'',None],['👩\u200d🔬','東京','שלום','مرحبا','a\u0301\u0327','']]
columns=[['é','👩\u200d🔬'],[None,'東京'],['e\u0301','שלום'],[None,'مرحبا'],['','a\u0301\u0327'],[None,'']]
carry=[['é','👩\u200d🔬'],['é','東京'],['e\u0301','שלום'],['e\u0301','مرحبا'],['','a\u0301\u0327'],['','']]
def check(id,a,expected):
 try:
  b=header_paths(a);r=restore_headers(b)
  actual=dict(columns=b['columns'],restored=r)
 except ValueError:actual='refused'
 cases.append(dict(id=id,args=a,expected=expected,actual=actual,pass_=expected==actual))
for policy,e in [('literal',columns),('carry_horizontal_missing',carry)]:
 args=dict(headers=rows,policy=policy)
 exp=dict(columns=[dict(id=f'col_{i+1:03}',raw=c,effective=e[i]) for i,c in enumerate(columns)],restored=args)
 check(policy,args,exp)
# 128 Unicode code points, not UTF-16 units or grapheme count.
for n in [128,129]:
 v='🪴'*n;a=dict(headers=[[v]],policy='literal')
 exp=dict(columns=[dict(id='col_001',raw=[v],effective=[v])],restored=a) if n==128 else 'refused'
 check(f'astral-codepoint-bound-{n}',a,exp)
for id,value in [('line-break','a\nb'),('tab','a\tb')]:
 check(id,dict(headers=[[value]],policy='literal'),'refused')
x=header_paths(dict(headers=rows,policy='carry_horizontal_missing'));x['columns'][3]['effective'][0]='é'
try:restore_headers(x);a='accepted'
except ValueError:a='refused'
cases.append(dict(id='normalized-effective-variant-refused',expected='refused',actual=a,pass_=a=='refused'))
assert unicodedata.normalize('NFC',rows[0][0])==unicodedata.normalize('NFC',rows[0][2]) and rows[0][0]!=rows[0][2]
print(json.dumps(dict(target_commit='5281c5a12e0bdb9f7cf0f14b6123f32567d186c6',target_sha256=hashlib.sha256(Path('header_paths.py').read_bytes()).hexdigest(),unicode_version=unicodedata.unidata_version,python=sys.version,scope='plain-text code point preservation, no grapheme rendering or bidirectional display proof',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
