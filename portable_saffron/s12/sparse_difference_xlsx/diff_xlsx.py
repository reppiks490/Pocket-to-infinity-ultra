"""Literal abstract forward-difference workbook archive; no formula evaluation."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'differences.py': '40449fadfe6eb85f3ba0112e92760bf7fd9d0c5d19e5d1fb3d3b09df2d96fb14', 'rounding.py': 'a6973559bb75c024f079a7e97ec891cbc6299d83aab0d4e0ed3892524e711a2d', 'sparse_diff.py': '7f3bf4c3dfb4eaaee014b51c961c86da662913db5e810d7bc40a3f1f2b9035c0', 'diff_csv.py': '3cb6c7c282d424137f50dcadcd4a4a6c9751b350bc161aaf3f3d4a1447a9173b', 'literal_allocation_xlsx.py': 'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>65536:raise ValueError('bounded input')
 for p,h in PINS.items():
  if sha(Path(__file__).with_name(p).read_bytes())!=h:raise ValueError('dependency mismatch')
 from sparse_diff import evaluate
 from diff_csv import export
 from literal_allocation_xlsx import build
 a=json.loads(raw.decode('utf8'));source=export(a).encode();report=(json.dumps(evaluate(a),sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True));header,data=rows[0],rows[1:];files={'differences.csv':source,'differences.json':report};parts=[]
 for start in range(0,len(data),127):
  batch=data[start:start+127];result=build({'rows':[[{'type':'text','value':v} for v in row] for row in [header]+batch]});b=base64.b64decode(result['xlsx_base64'],validate=True)
  if sha(b)!=result['sha256']:raise ValueError('workbook mismatch')
  name=f'part-{len(parts)+1:02d}.xlsx';files[name]=b;parts.append(dict(file=name,start_data_row=start+1,data_rows=len(batch),sha256=sha(b),bytes=len(b)))
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(report),data_rows=len(data),columns=len(header),parts=parts,scope='Literal abstract forward-difference coverage rows; no Office invocation.'),sort_keys=True,indent=2)+'\n').encode()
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
