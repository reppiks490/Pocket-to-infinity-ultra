"""Export only a coverage CSV that the pinned inverse actually accepts unchanged."""
from pathlib import Path
import hashlib,json,subprocess,sys
LIMIT=1048576
CSV_LIMIT=262144
PINS={"compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23"}
ROOT=Path(__file__).resolve().parent
def fixed(name,raw):
    p=subprocess.run([sys.executable,"-B",str(ROOT/name)],input=raw,capture_output=True,timeout=10)
    if p.returncode:raise ValueError(p.stderr.decode("utf8",errors="replace").strip()[:500])
    return p.stdout
def encode(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 1048576 bytes")
    for name,h in PINS.items():
        f=ROOT/name
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest()!=h:raise ValueError("missing or mismatched pinned coverage dependency: "+name)
    compact=fixed("compact_coverage.py",raw)
    csv=fixed("coverage_csv.py",compact)
    if len(csv)>CSV_LIMIT:raise ValueError("CSV exceeds 262144 bytes; use compact JSON or reduce source scope")
    restored=fixed("coverage_import.py",csv)
    if json.loads(restored)!=json.loads(compact):raise ValueError("typed CSV roundtrip differs")
    return csv
def main():
    try:out=encode(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError,subprocess.TimeoutExpired,OSError) as e:
        print("Invalid input:",e,file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
