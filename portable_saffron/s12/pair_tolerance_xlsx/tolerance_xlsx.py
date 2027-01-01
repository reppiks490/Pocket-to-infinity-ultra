"""Literal abstract pair tolerance quality workbook archive; no formula evaluation."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'decimal_representation.py': '479b2a4834eef35b17d94dc1fe873a2d0e1587c54f3f80a9ad46d19e6fa11e41', 'decimal_display.py': 'fb7de926880a827986cc90f1aa8a1fba8087352098f61afe02718777d3077a3d', 'pair_tolerance.py': 'e3228b6518673fb6101c92b45d4e8542b784f51159d2a0cb4e4674dad126154f', 'tolerance_display.py': 'bac1cf207ba18461872ecb045adbd84b33b105507138fd74bfbad91755ee5258', 'sparse_tolerance.py': 'ad5a4737b6b1685d57d551c36d8592022d9f3d8871a1c6d80468e5af46868271', 'tolerance_csv.py': '90713ee9c568f5d28254cca83dc9451a0ed38235de4934b4653c61809662d0f5', 'literal_allocation_xlsx.py': 'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>65536:raise ValueError('bounded input')
 for p,h in PINS.items():
  if sha(Path(__file__).with_name(p).read_bytes())!=h:raise ValueError('dependency mismatch')
 from sparse_tolerance import sparse
 from pair_tolerance import load
 from tolerance_csv import export
 from literal_allocation_xlsx import build
 a=load(raw.decode('utf8'));source=export(a).encode();report=(json.dumps(sparse(a),sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True));header,data=rows[0],rows[1:];files={'pair_tolerance.csv':source,'pair_tolerance.json':report};parts=[]
 for start in range(0,len(data),127):
  batch=data[start:start+127];result=build({'rows':[[{'type':'text','value':v} for v in row] for row in [header]+batch]});b=base64.b64decode(result['xlsx_base64'],validate=True)
  if sha(b)!=result['sha256']:raise ValueError('workbook mismatch')
  name=f'part-{len(parts)+1:02d}.xlsx';files[name]=b;parts.append(dict(file=name,start_data_row=start+1,data_rows=len(batch),sha256=sha(b),bytes=len(b)))
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(report),data_rows=len(data),columns=len(header),parts=parts,scope='Literal abstract pair tolerance quality rows; no Office invocation.'),sort_keys=True,indent=2)+'\n').encode()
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
