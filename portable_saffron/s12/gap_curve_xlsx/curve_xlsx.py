"""Literal XLSX partitions for a gap-aware curve, preserving exact CSV."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'curve.py':'3776966646359e6d92185182e18fc63fab16e939dede076e2287f6f5cac4f742','curve_gap.py':'f72482631c13660890c0d2c4254c02a907ffae59892631fa597df078cf626156','curve_csv.py':'9995ef3fdb03b38107ce843e1a2832c0c4f603adac843e7afaf8ad244e486085','literal_allocation_xlsx.py':'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>500000:raise ValueError('bounded input')
 p=Path(__file__).resolve().parent
 for f,h in PINS.items():
  if sha((p/f).read_bytes())!=h:raise ValueError('dependency mismatch')
 from curve import unique
 from curve_gap import audit
 from curve_csv import export
 from literal_allocation_xlsx import build
 a=json.loads(raw.decode('utf8'),object_pairs_hook=unique)
 data=export(a).encode();report=(json.dumps(audit(a),ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(data.decode(),newline=''),strict=True));header,body=rows[0],rows[1:]
 files={'curve.csv':data,'curve.json':report};parts=[]
 for start in range(0,len(body),127):
  chunk=body[start:start+127];r=build({'rows':[[{'type':'text','value':v} for v in row] for row in [header]+chunk]});b=base64.b64decode(r['xlsx_base64'],validate=True)
  if sha(b)!=r['sha256']:raise ValueError('workbook mismatch')
  name=f'part-{len(parts)+1:02d}.xlsx';files[name]=b;parts.append(dict(file=name,start_data_row=start+1,data_rows=len(chunk),sha256=sha(b),bytes=len(b)))
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(data),report_sha256=sha(report),data_rows=len(body),columns=len(header),parts=parts,scope='Literal curve CSV/JSON, no formula evaluation or native application proof.'),indent=2,sort_keys=True)+'\n').encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 out=buf.getvalue()
 with zipfile.ZipFile(io.BytesIO(out)) as z:
  if z.testzip() is not None or set(z.namelist())!=set(files) or any(z.read(n)!=b for n,b in files.items()):raise ValueError('archive mismatch')
 return out
if __name__=='__main__':
 try:sys.stdout.buffer.write(generate(sys.stdin.buffer.read(500001)))
 except (ValueError,TypeError,RecursionError,UnicodeError,zipfile.BadZipFile) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
