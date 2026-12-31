"""Inert typed original-page and logical-slot inventory summary, no raw page text."""
import csv,hashlib,io,json,sys
from pathlib import Path
from booklet_coverage import cover
PIN="7690794923dbd9edb9f7c30b40864e7f3a41bd608778f0e7451a51dc27d7dcb1"
HEADER=("kind","key","value","page","sheet","position","state","source_sha256","codepoints","utf8_bytes")
def enc(v):
    if v is None:return "n:"
    if type(v) is int:return "i:"+str(v)
    if type(v) is str:return "s:"+v
    raise ValueError("unsupported field")
def export_csv(a):
    if hashlib.sha256(Path(__file__).with_name("booklet_coverage.py").read_bytes()).hexdigest()!=PIN:raise ValueError("coverage source mismatch")
    r=cover(a);digest=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    def row(**kw):w.writerow([enc(kw.get(k)) for k in HEADER])
    for k,v in {"schema":"booklet-coverage-v1","title":r["title"],**r["summary"],"canonical_coverage_sha256":digest}.items():
        row(kind="meta",key=k,value=v)
    for p in r["pages"]:row(kind="page",**p)
    for p in r["slots"]:row(kind="slot",**p)
    return s.getvalue()
def verify_csv(a,s):
    if type(s) is not str or len(s)>1_000_000 or export_csv(a)!=s:raise ValueError("noncanonical or altered summary")
    return True
if __name__=="__main__":sys.stdout.buffer.write(export_csv(json.load(sys.stdin)).encode("utf-8"))
