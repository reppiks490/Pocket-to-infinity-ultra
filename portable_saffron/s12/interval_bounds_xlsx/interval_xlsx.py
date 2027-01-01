"""Generate literal workbook-format fixture from typed rational batch CSV."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'bounds.py':'de8b06d6e6267712cc124edce2eacbf0e01ba9286cda89bc60778d5f4fe19bca','enclosure.py':'ba5a809f1d0d880e49bc559cafe311b8c076ec3c9ffd8139af811c14fdaaf02b','sparse_interval.py':'e6ab9af033c901739a631e31aab78237ea1cfaaa58109d059028f1c1feb54cb7','interval_csv.py':'d2c46da88b9bece272a57e6a7a18673a4968537d414c7aabb3b6a5507ca16022','literal_allocation_xlsx.py':'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>65536:raise ValueError('bounded input')
 for p,h in PINS.items():
  if sha(Path(__file__).with_name(p).read_bytes())!=h:raise ValueError('dependency mismatch')
 from sparse_interval import evaluate
 from interval_csv import export
 from literal_allocation_xlsx import build
 a=json.loads(raw.decode('utf8'));source=export(a).encode();report=(json.dumps(evaluate(a),sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True))
 r=build({'rows':[[{'type':'text','value':v} for v in row] for row in rows]})
 b=base64.b64decode(r['xlsx_base64'],validate=True)
 if sha(b)!=r['sha256']:raise ValueError('workbook mismatch')
 files={'interval.csv':source,'interval.json':report,'interval.xlsx':b}
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(report),data_rows=len(rows)-1,columns=len(rows[0]),workbook_sha256=sha(b),scope='Literal abstract interval arithmetic; no Office invocation.'),sort_keys=True,indent=2)+'\n').encode()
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
