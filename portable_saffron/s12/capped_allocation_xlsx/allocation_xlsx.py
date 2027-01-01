"""Literal XLSX partitions and exact CSV/JSON for synthetic capped allocation."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={'allocation_csv.py':'7f330a6d9f55d86fcadd44fd74b9169b1182eaf8a07ea25b681328a9c1ec6b5b','allocation_observation.py':'18c1627861f9c74764b8d6952c026886a913f4b82e2b92aaf4415b0f02513d74','capped_allocate.py':'daae3dcd71f6332344c65cb7593d4fabbf8056822310ad14b85bd826b6bcae42','literal_allocation_xlsx.py':'c33c6f20599175d4b5e87e0abb36de26f121e7c2d0cfd25652b3c5abdc4a91f0'}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
 if type(raw) is not bytes or len(raw)>500000:raise ValueError('bounded input')
 p=Path(__file__).resolve().parent
 for name,h in PINS.items():
  if sha((p/name).read_bytes())!=h:raise ValueError('dependency mismatch')
 from allocation_csv import export
 from allocation_observation import audit
 from capped_allocate import unique
 from literal_allocation_xlsx import build
 a=json.loads(raw.decode('utf8'),object_pairs_hook=unique)
 source=export(a).encode();receipt=(json.dumps(audit(a),ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
 rows=list(csv.reader(io.StringIO(source.decode(),newline=''),strict=True));header,data=rows[0],rows[1:];files={'allocation.csv':source,'allocation.json':receipt};parts=[]
 for start in range(0,len(data),127):
  batch=data[start:start+127];result=build({'rows':[[{'type':'text','value':v} for v in row] for row in [header]+batch]});payload=base64.b64decode(result['xlsx_base64'],validate=True)
  if sha(payload)!=result['sha256']:raise ValueError('generated workbook mismatch')
  name=f'part-{len(parts)+1:02d}.xlsx';files[name]=payload;parts.append(dict(file=name,start_data_row=start+1,data_rows=len(batch),sha256=sha(payload),bytes=len(payload)))
 manifest=dict(input_sha256=sha(raw),csv_sha256=sha(source),report_sha256=sha(receipt),data_rows=len(data),columns=len(header),parts=parts,scope='Literal synthetic allocation, no formulas, no native spreadsheet import.')
 files['MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for n,payload in sorted(files.items()):
   info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,payload)
 with zipfile.ZipFile(io.BytesIO(b.getvalue())) as z:
  if z.testzip() is not None or set(z.namelist())!=set(files) or any(z.read(n)!=v for n,v in files.items()):raise ValueError('archive mismatch')
 return b.getvalue()
if __name__=='__main__':
 try:sys.stdout.buffer.write(generate(sys.stdin.buffer.read(500001)))
 except (ValueError,TypeError,UnicodeError,RecursionError,zipfile.BadZipFile) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
