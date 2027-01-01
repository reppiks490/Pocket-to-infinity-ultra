"""Literal formal polynomial enclosure workbook archive; no formula evaluation."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'bernstein.py': 'e49383f244a44689d8f8154986a134cf653b037d4b5033c89c6a7a4bcfa2a286', 'bernstein_display.py': '68f6635ec0905bd1798776fe358f0a2f47ef93c127e2676f85a1df51d643e961', 'sparse_bernstein.py': '53cc9e1202f3448e92aee288e6a57ed846f14fcd4b95c9b9f3b569a11ab3c67c', 'bernstein_csv.py': '2c5777e658704ebcab15b1bd628ef38cda852e8246d0a409369c97b1024cb527', 'literal_allocation_xlsx.py': 'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>65536:raise ValueError('bounded input')
 for p,h in PINS.items():
  if sha(Path(__file__).with_name(p).read_bytes())!=h:raise ValueError('dependency mismatch')
 from sparse_bernstein import sparse
 from bernstein import load
 from bernstein_csv import export
 from literal_allocation_xlsx import build
 a=load(raw.decode('utf8'));source=export(a).encode();report=(json.dumps(sparse(a),sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True));header,data=rows[0],rows[1:];files={'bernstein.csv':source,'bernstein.json':report};parts=[]
 for start in range(0,len(data),127):
  batch=data[start:start+127];result=build({'rows':[[{'type':'text','value':v} for v in row] for row in [header]+batch]});b=base64.b64decode(result['xlsx_base64'],validate=True)
  if sha(b)!=result['sha256']:raise ValueError('workbook mismatch')
  name=f'part-{len(parts)+1:02d}.xlsx';files[name]=b;parts.append(dict(file=name,start_data_row=start+1,data_rows=len(batch),sha256=sha(b),bytes=len(b)))
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(report),data_rows=len(data),columns=len(header),parts=parts,scope='Literal formal polynomial enclosure rows; no Office invocation.'),sort_keys=True,indent=2)+'\n').encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
 out=buf.getvalue()
 with zipfile.ZipFile(io.BytesIO(out)) as z:
  if z.testzip() is not None or set(z.namelist())!=set(files) or any(z.read(n)!=b for n,b in files.items()):raise ValueError('archive mismatch')
 return out
if __name__=='__main__':
 try:sys.stdout.buffer.write(generate(sys.stdin.buffer.read(65537)))
 except (ValueError,TypeError,UnicodeError,RecursionError,zipfile.BadZipFile) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
