"""Literal abstract absolute dispersion evidence workbook archive; no formula evaluation."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'dispersion.py': 'c0da4a41352bcdd21d36793ed686b4e0d7be52f43c5e1a2ce525156b7f699cd0', 'dispersion_display.py': '9c0a402237c793a484ee50518bfc87396680b320973010b95388c8bafebc9346', 'sparse_dispersion.py': '80aea9921f3e7203ac2ba9e166008c83f024dffbab270d3b9d9358f5b6e0631e', 'dispersion_csv.py': '5c3e944862d4ba50fc2a5aa38c410311764bf62defa527a804a1a1503a4d5caf', 'literal_allocation_xlsx.py': 'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def literal_units(row):return sum(len(v.encode('utf-16-le',errors='surrogatepass'))//2 for v in row)
def partition(header,data):
    start=0;batch=[];header_units=literal_units(header);units=header_units
    for row in data:
        n=literal_units(row)
        if header_units+n>250000:raise ValueError('single row literal budget')
        if batch and (len(batch)==127 or units+n>250000):
            yield start,batch,units
            start+=len(batch);batch=[];units=header_units
        batch.append(row);units+=n
    if batch:yield start,batch,units
def generate(raw):
 if type(raw) is not bytes or len(raw)>65536:raise ValueError('bounded input')
 for p,h in PINS.items():
  if sha(Path(__file__).with_name(p).read_bytes())!=h:raise ValueError('dependency mismatch')
 from sparse_dispersion import sparse
 from dispersion import load
 from dispersion_csv import export
 from literal_allocation_xlsx import build
 a=load(raw.decode('utf8'));source=export(a).encode();report=(json.dumps(sparse(a),sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True));header,data=rows[0],rows[1:];files={'dispersion.csv':source,'dispersion.json':report};parts=[]
 for start,batch,units in partition(header,data):
  result=build({'rows':[[{'type':'text','value':v} for v in row] for row in [header]+batch]});b=base64.b64decode(result['xlsx_base64'],validate=True)
  if sha(b)!=result['sha256']:raise ValueError('workbook mismatch')
  name=f'part-{len(parts)+1:02d}.xlsx';files[name]=b;parts.append(dict(file=name,start_data_row=start+1,data_rows=len(batch),literal_utf16_units=units,sha256=sha(b),bytes=len(b)))
 files['MANIFEST.json']=(json.dumps(dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(report),data_rows=len(data),columns=len(header),parts=parts,scope='Literal abstract absolute dispersion evidence rows; 127-row and 250000 UTF-16-unit part limits including header; no Office invocation.'),sort_keys=True,indent=2)+'\n').encode()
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
