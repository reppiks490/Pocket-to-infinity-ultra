"""Literal abstract signed contrast coverage workbook archive; no formula evaluation."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'linear_contrast.py': '185e1ed7db486f68d6fe474f3613bd7527e70229084803bb3923997fcceabbc1', 'linear_contrast_display.py': 'df17651d4d5ddd81cd87080f7d3db168149afd530a94d1dfa31f7ddb0bd90100', 'sparse_linear_contrast.py': '5a6e598049b1c11e8e34e1644aac8d2227efd002e3eaffe54631bfc226cfa1e4', 'linear_contrast_csv.py': '37f5dcf2930a3b5308d7078b55a5310ce44d2e37a4e161c65d14ea7861e21bb2', 'literal_allocation_xlsx.py': 'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>65536:raise ValueError('bounded input')
 for p,h in PINS.items():
  if sha(Path(__file__).with_name(p).read_bytes())!=h:raise ValueError('dependency mismatch')
 from sparse_linear_contrast import sparse
 from linear_contrast import load
 from linear_contrast_csv import export
 from literal_allocation_xlsx import build
 a=load(raw.decode('utf8'));source=export(a).encode();report=(json.dumps(sparse(a),sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True));header,data=rows[0],rows[1:];files={'linear_contrast.csv':source,'linear_contrast.json':report};parts=[]
 for start in range(0,len(data),127):
  batch=data[start:start+127]
  for col in range(0,len(header),32):
   result=build({'rows':[[{'type':'text','value':v} for v in row[col:col+32]] for row in [header]+batch]});b=base64.b64decode(result['xlsx_base64'],validate=True)
   if sha(b)!=result['sha256']:raise ValueError('workbook mismatch')
   name=f'part-{len(parts)+1:02d}.xlsx';files[name]=b;parts.append(dict(file=name,start_data_row=start+1,data_rows=len(batch),start_column=col+1,columns=len(header[col:col+32]),sha256=sha(b),bytes=len(b)))
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(report),data_rows=len(data),columns=len(header),parts=parts,scope='Literal abstract signed contrast coverage rows; no Office invocation.'),sort_keys=True,indent=2)+'\n').encode()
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
