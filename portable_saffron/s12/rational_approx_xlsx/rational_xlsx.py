"""Generate literal workbook-format fixture from typed rational batch CSV."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'approx.py':'615090820bb7165d757f501d728daf0556662c09b78913f50fcea6ab98960deb','tolerance.py':'b3fc4957592157dd8e6d3f9b7c4df527245b977813562ba0f5c13ab22448a603','sparse.py':'e8f7163c8cfb31bc4dc6ee05016e46e16b8104952d8f12a4e3fa20e7f5994686','rational_csv.py':'13a6322f99cc7f757547c5dff73f9431667631d56604637c3a302d0f848638f3','literal_allocation_xlsx.py':'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>65536:raise ValueError('bounded input')
 for p,h in PINS.items():
  if sha(Path(__file__).with_name(p).read_bytes())!=h:raise ValueError('dependency mismatch')
 from sparse import evaluate
 from rational_csv import export
 from literal_allocation_xlsx import build
 a=json.loads(raw.decode('utf8'));source=export(a).encode();report=(json.dumps(evaluate(a),sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True))
 r=build({'rows':[[{'type':'text','value':v} for v in row] for row in rows]})
 b=base64.b64decode(r['xlsx_base64'],validate=True)
 if sha(b)!=r['sha256']:raise ValueError('workbook mismatch')
 files={'rational.csv':source,'rational.json':report,'rational.xlsx':b}
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(report),data_rows=len(rows)-1,columns=len(rows[0]),workbook_sha256=sha(b),scope='Literal exact rational representation; no Office invocation.'),sort_keys=True,indent=2)+'\n').encode()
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
