import base64,csv,io,json,hashlib,sys
from pathlib import Path
from document_ops import checked_delimited
from csvqa import audit
headers=['item','notes','amount']
rows=[['e\u0301','a,b; c\t d',0],['é','said "yes"\r\nnext',None],['🪴','',7],['plain','line\nbreak','']]
expected=[headers,['e\u0301','a,b; c\t d','0'],['é','said "yes"\r\nnext',''],['🪴','','7'],['plain','line\nbreak','']]
cases=[]
for name,delim in [('comma',','),('semicolon',';'),('tab','\t')]:
 for bom in [False,True]:
  args=dict(headers=headers,rows=rows,delimiter=name,bom=bom)
  r=checked_delimited(args);raw=base64.b64decode(r['file']['base64'],validate=True)
  parsed=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),delimiter=delim,strict=True))
  want=dict(rows=expected,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),protected=0,bom=bom)
  got=dict(rows=parsed,bytes=r['bytes'],sha256=r['sha256'],protected=r['protected'],bom=raw.startswith(b'\xef\xbb\xbf'))
  # CSV is structurally round-trippable but cannot distinguish None and empty string.
  assert parsed[2][2]==parsed[4][2]=='' and rows[1][2] is None and rows[3][2]==''
  if name=='comma':
   e=[];rc=audit(io.BytesIO(raw),['amount'],2,e.append);summary=e[-1]
   want['audit']={'rc':0,'rows':4,'numeric_cells':4,'missing':2,'width_mismatch':0,'chunks':2,'complete':True}
   got['audit']={'rc':rc,**{k:summary[k] for k in want['audit'] if k!='rc'}}
  cases.append(dict(id=f'{name}-bom-{bom}',args=args,expected=want,actual=got,pass_=got==want))
# Widths must fail generator; omitted cell is not equal to blank cell.
try:checked_delimited(dict(headers=headers,rows=[['x','y']],delimiter='comma',bom=False));out='accepted'
except ValueError:out='refused'
cases.append(dict(id='absent-cell-rejected',expected='refused',actual=out,pass_=out=='refused'))
# A naive physical-line count overcounts logical records, detecting wrong parsing.
assert raw.count(b'\n')>len(expected)
print(json.dumps(dict(targets=[dict(commit='daefae5d82e2f06337748607a132e0c2f0482b16',module='document_ops.py',sha256=hashlib.sha256(Path('document_ops.py').read_bytes()).hexdigest()),dict(commit='9f03f870f02a94baad9d2fe17551c56dd4c88e84',module='csvqa.py',sha256=hashlib.sha256(Path('csvqa.py').read_bytes()).hexdigest())],python=sys.version,scope='artifact + parser; comma only AQ audit; None versus empty collapsed by CSV contract, not typed transport; no spreadsheet execution',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
