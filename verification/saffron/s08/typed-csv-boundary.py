import json,hashlib,sys,csv,io,base64
from pathlib import Path
from inert_table import encode,decode
p=Path('export-audit-interop-result.json').read_bytes();assert hashlib.sha256(p).hexdigest()=='ef44cd4029cc35be5f365bc1356edfee2b3630a5b1dc027d6335518d9de0c615'
receipt=next(c for c in json.loads(p)['cases'] if c['id']=='comma-bom-False')
source=receipt['args'];t=dict(headers=source['headers'],rows=source['rows'])
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def independently_read(s):
 # Plain RFC-style CSV record reader followed by literal JSON base64 tokens, no spreadsheet engine.
 rows=list(csv.reader(io.StringIO(s,newline=''),strict=True))
 def cell(x):
  assert x.startswith('L14_');p=x[4:];return json.loads(base64.urlsafe_b64decode(p+'='*(-len(p)%4)))
 vals=[[cell(x) for x in row] for row in rows]
 return dict(headers=vals[0],rows=vals[1:])
cases=[]
for id,table in [('prior-csv-loss-input',t),('utf8-limit-emoji',dict(headers=['label'],rows=[['🪴'*512]]))]:
 e=encode(table);r=decode(e['transport'],e['manifest']);parsed=independently_read(e['transport'])
 h=hashlib.sha256(canonical(table).encode('ascii')).hexdigest()
 integrity=(e['manifest']['table_sha256']==h and e['manifest']['transport_sha256']==hashlib.sha256(e['transport'].encode('ascii')).hexdigest())
 actual=dict(roundtrip=canonical(r)==canonical(table),independent_parser=canonical(parsed)==canonical(table),integrity=integrity,records=e['transport'].count('\n'))
 expected=dict(roundtrip=True,independent_parser=True,integrity=True,records=len(table['rows'])+1)
 cases.append(dict(id=id,args=table,expected=expected,actual=actual,table_sha256=h,transport_sha256=e['manifest']['transport_sha256'],transport_bytes=len(e['transport']),pass_=expected==actual))
try:encode(dict(headers=['label'],rows=[['🪴'*513]]));actual='accepted'
except ValueError as e:actual=str(e)
cases.append(dict(id='utf8-limit-over-by-four',input=dict(label='🪴',repeat=513),expected='text_too_large',actual=actual,pass_=actual=='text_too_large'))
# Earlier ordinary CSV projection had identical blanks for null and empty; typed transport preserves.
assert receipt['actual']['rows'][2][2]==receipt['actual']['rows'][4][2]=='' and t['rows'][1][2] is None and t['rows'][3][2]==''
print(json.dumps(dict(target_commit='119965166434b73c7edef08391f89b32c80e68ad',target_sha256=hashlib.sha256(Path('inert_table.py').read_bytes()).hexdigest(),prior_receipt_sha256=hashlib.sha256(p).hexdigest(),python=sys.version,scope='encoded inert CSV transport is not ordinary human-editable CSV; earlier exact input reused on distinct target; no spreadsheet formula or application execution',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
