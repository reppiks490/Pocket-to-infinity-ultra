"""Generate numbered literal XLSX summary parts plus authoritative typed CSV, never read input archives."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={"quality_csv.py":"bad8ef5cb111a08bad8ba1f6a0457913481ca0f728f8cf162ccfc4bcbc3e09fe","literal_typed_xlsx.py":"e07fb6532ac83e4d7e55ab0712720123cab11009db8242392dca9d7b87130226"}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
    root=Path(__file__).resolve().parent
    for n,h in PINS.items():
        if sha((root/n).read_bytes())!=h:raise ValueError("dependency mismatch")
    from quality_csv import export
    from literal_typed_xlsx import build
    source=export(raw);rows=list(csv.reader(io.StringIO(source.decode(),newline=""),strict=True))
    head,data=rows[0],rows[1:];files={"summary.csv":source};parts=[]
    for pos in range(0,len(data),127):
        batch=data[pos:pos+127];grid=[[{"type":"text","value":v} for v in row] for row in [head]+batch]
        result=build({"rows":grid});payload=base64.b64decode(result["xlsx_base64"],validate=True)
        if sha(payload)!=result["sha256"]:raise ValueError("generated workbook mismatch")
        name=f"part-{len(parts)+1:02d}.xlsx";files[name]=payload
        parts.append({"file":name,"start_data_row":pos+1,"data_rows":len(batch),"sha256":sha(payload),"bytes":len(payload)})
    manifest={"input_sha256":sha(raw),"csv_sha256":sha(source),"data_rows":len(data),"columns":len(head),"parts":parts,"scope":"All workbook cells literal text; summary CSV authoritative; preserve part and row order. Full pair details remain JSON. No spreadsheet app verification."}
    files["MANIFEST.json"]=(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(files.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
    out=buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(out)) as z:
        if z.testzip() is not None or set(z.namelist())!=set(files) or any(z.read(n)!=b for n,b in files.items()):raise ValueError("generated archive mismatch")
    return out
def main():
    try:sys.stdout.buffer.write(generate(sys.stdin.buffer.read(262145)))
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError,csv.Error,zipfile.BadZipFile):print("Invalid quality workbook input or unsupported literal label",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
