import csv,io,json,hashlib,platform
from csvqa import audit
def fingerprint(rows):
    blocks=[]
    for row in rows:
        b=json.dumps(row,ensure_ascii=True,separators=(',',':')).encode()
        blocks.extend([len(b).to_bytes(8,'big'),b])
    return hashlib.sha256(b''.join(blocks)).hexdigest()
def run(data,numeric,chunk=2):
    events=[];rc=audit(io.BytesIO(data),numeric,chunk,events.append)
    return rc,events
cases=[]
# Exact independently specified logical rows; no spreadsheet app or formulas executed.
header=['label','quantity','note']
rows=[['café','0','a"b'],['雪','','line1\r\nline2'],['e\u0301',' ',''],['last','4.25','literal\nline'],['absent','3']]
s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n');w.writerow(header);w.writerows(rows)
data=b'\xef\xbb\xbf'+s.getvalue().encode('utf-8')
expected_summary={'status':'complete','rows':5,'width_mismatch':1,'numeric_cells':4,'missing':2,'nonfinite':0,'invalid_numeric':0,'chunks':3,'physical_lines_read':8,'bytes_read':len(data)}
# Last physical line no newline still a complete logical row.
for name,raw,physical in [('BOM-CRLF-unicode',data,8),('no-final-CRLF',data[:-2],8)]:
    rc,events=run(raw,['quantity']);expected={**expected_summary,'bytes_read':len(raw),'physical_lines_read':physical}
    actual={k:events[-1][k] for k in expected};hashes=[x['sha256'] for x in events[:-1]];wanted=[fingerprint(rows[i:i+2]) for i in range(0,len(rows),2)]
    cases.append(dict(caseId=name,inputHex=raw.hex(),expected=expected,actual=actual,expectedChunkHashes=wanted,actualChunkHashes=hashes,result='PASS' if rc==0 and expected==actual and hashes==wanted else 'FAIL'))
# Invalid quoted record following exact known prefix; partial record never counted.
bad=b'label,quantity\r\nvalid,2\r\n"unterminated\r\nx,3'
rc,e=run(bad,['quantity']);a={k:e[-1][k] for k in ['status','reason','rows','parse_anomalies','bytes_read']}
expected={'status':'partial','reason':'csv_parse','rows':1,'parse_anomalies':1,'bytes_read':len(bad)}
cases.append(dict(caseId='partial-prefix',inputHex=bad.hex(),expected=expected,actual=a,result='REFUSED_AS_EXPECTED' if rc==2 and expected==a and e[0]['sha256']==fingerprint([['valid','2']]) else 'FAIL'))
# A naive CSV split loses escaping and embedded line delimiters; digest must differ.
naive=[line.split(',') for line in data.decode('utf-8-sig').splitlines()[1:]]
assert fingerprint(naive)!=fingerprint(rows)
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',targetCommit='9f03f870f02a94baad9d2fe17551c56dd4c88e84',targetBlob='d627da542843e8cf42e9805be3da34584a3da497',python=platform.python_version(),passCount=sum(c['result']=='PASS' for c in cases),refusals=sum(c['result']=='REFUSED_AS_EXPECTED' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),naiveSplitNegativeControlDetected=True,cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
