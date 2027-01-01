"""Literal synthetic score coverage workbook bundle; exact diagnostic values only."""
import base64,csv,hashlib,io,json,sys,zipfile
from pathlib import Path
PINS={"score_csv.py":"7c5c5d658e897023f668890f675f024161d28ec94ac36449fc2bdb6e8f1b94de","score_coverage.py":"ef751bafb9c961d667b56cadbe1944bf639513cb9eb067ca50113b5f9664c604","score_round.py":"1366d051d8b09591711c2c4aba6513b6548fcb9abac5099ebc3eec83ef6e7618","literal_typed_xlsx.py":"e07fb6532ac83e4d7e55ab0712720123cab11009db8242392dca9d7b87130226"}
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(raw):
    if type(raw) is not bytes or len(raw)>500_000:raise ValueError("bounded UTF-8 JSON required")
    root=Path(__file__).resolve().parent
    for n,h in PINS.items():
        if sha((root/n).read_bytes())!=h:raise ValueError("dependency mismatch")
    from score_csv import export
    from score_coverage import audit
    from score_round import parse
    from literal_typed_xlsx import build
    a=parse(raw.decode("utf-8"))
    source=export(a).encode("utf-8")
    receipt=(json.dumps(audit(a),ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
    rows=list(csv.reader(io.StringIO(source.decode(),newline=""),strict=True))
    head,data=rows[0],rows[1:];files={"coverage.csv":source,"coverage.json":receipt};parts=[]
    for pos in range(0,len(data),127):
        batch=data[pos:pos+127];grid=[[{"type":"text","value":v} for v in row] for row in [head]+batch]
        result=build({"rows":grid});payload=base64.b64decode(result["xlsx_base64"],validate=True)
        if sha(payload)!=result["sha256"]:raise ValueError("generated workbook mismatch")
        name=f"part-{len(parts)+1:02d}.xlsx";files[name]=payload
        parts.append({"file":name,"start_data_row":pos+1,"data_rows":len(batch),"sha256":sha(payload),"bytes":len(payload)})
    manifest={"input_sha256":sha(raw),"csv_sha256":sha(source),"coverage_json_sha256":sha(receipt),"data_rows":len(data),"columns":len(head),"parts":parts,"scope":"Literal text cells only. Typed synthetic score coverage CSV and JSON authoritative; no rounding or native import."}
    files["MANIFEST.json"]=(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):
            info=zipfile.ZipInfo(n,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,b)
    out=buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(out)) as z:
        if z.testzip() is not None or set(z.namelist())!=set(files) or any(z.read(n)!=b for n,b in files.items()):raise ValueError("generated archive mismatch")
    return out
if __name__=="__main__":
    try:sys.stdout.buffer.write(generate(sys.stdin.buffer.read(500_001)))
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError,csv.Error,zipfile.BadZipFile):print("Invalid or unsupported literal score coverage input",file=sys.stderr);raise SystemExit(2)
