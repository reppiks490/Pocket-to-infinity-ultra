"""Literal abstract count-table quality workbook archive; no formula evaluation."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'decimal_representation.py': '479b2a4834eef35b17d94dc1fe873a2d0e1587c54f3f80a9ad46d19e6fa11e41', 'decimal_display.py': 'fb7de926880a827986cc90f1aa8a1fba8087352098f61afe02718777d3077a3d', 'contingency.py': '37a678f5147773675377ee814d2b0af28d41fa710a2a4aad05029aead7bbb9b1', 'contingency_display.py': 'beee872fa66a0035f317fde6f26a4911ec52edb3998ce716cea1e11deb5469d9', 'sparse_contingency.py': '20cd66e67de6f11988bb81585626e364e45e415cba3b674068a481638a459a5b', 'contingency_csv.py': 'e071caec075d34c35febd118a050b0315556ef5cb18ae455acfec1832068d0f1', 'literal_allocation_xlsx.py': 'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>65536:raise ValueError('bounded input')
 for p,h in PINS.items():
  if sha(Path(__file__).with_name(p).read_bytes())!=h:raise ValueError('dependency mismatch')
 from sparse_contingency import sparse
 from contingency import load
 from contingency_csv import export
 from literal_allocation_xlsx import build
 a=load(raw.decode('utf8'));source=export(a).encode();report=(json.dumps(sparse(a),sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True));header,data=rows[0],rows[1:];files={'contingency_quality.csv':source,'contingency_quality.json':report};parts=[]
 for start in range(0,len(data),127):
  batch=data[start:start+127];result=build({'rows':[[{'type':'text','value':v} for v in row] for row in [header]+batch]});b=base64.b64decode(result['xlsx_base64'],validate=True)
  if sha(b)!=result['sha256']:raise ValueError('workbook mismatch')
  name=f'part-{len(parts)+1:02d}.xlsx';files[name]=b;parts.append(dict(file=name,start_data_row=start+1,data_rows=len(batch),sha256=sha(b),bytes=len(b)))
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(report),data_rows=len(data),columns=len(header),parts=parts,scope='Literal abstract count-table quality rows; no Office invocation.'),sort_keys=True,indent=2)+'\n').encode()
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
