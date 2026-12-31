"""Exact delivered-byte custody beside the pinned AQ03 logical CSV receipt."""
import argparse
import csv
import hashlib
import json
import sys
import types

SOURCE_SHA = "2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"
SOURCE_COMMIT = "9f03f870f02a94baad9d2fe17551c56dd4c88e84"
PINNED_SOURCE = "\"\"\"Streaming CSV quality receipts; outputs NDJSON and never emits cells.\"\"\"\nimport argparse\nimport csv\nimport hashlib\nimport json\nimport re\nimport sys\nfrom decimal import Decimal, InvalidOperation\n\nMAX_RECORD_BYTES = 262144\nMAX_LINE_BYTES = 65536\nMAX_COLUMNS = 1024\nNUM = re.compile(r\"[+-]?(?:[0-9]+(?:\\.[0-9]*)?|\\.[0-9]+)(?:[eE][+-]?[0-9]+)?\")\nSPECIAL = re.compile(r\"[+-]?(?:nan|snan|inf|infinity)\",re.IGNORECASE|re.ASCII)\n\nclass LimitError(Exception):\n    pass\n\nclass Lines:\n    \"\"\"Byte-bounded UTF-8 physical lines and per-logical-record budget.\"\"\"\n    def __init__(self, stream):\n        self.stream = stream\n        self.total = 0\n        self.record = 0\n        self.lines = 0\n    def __iter__(self):\n        return self\n    def __next__(self):\n        b=self.stream.readline(MAX_LINE_BYTES+1)\n        if not b:\n            raise StopIteration\n        self.total += len(b)\n        self.record += len(b)\n        self.lines += 1\n        if len(b)>MAX_LINE_BYTES or self.record>MAX_RECORD_BYTES:\n            raise LimitError\n        text=b.decode(\"utf-8\")\n        if self.lines==1:\n            text=text.removeprefix(\"\\ufeff\")\n        return text\n    def begin(self):\n        self.record=0\n\ndef category(s):\n    s=s.strip(\" \\t\")\n    if not s:\n        return \"missing\"\n    if SPECIAL.fullmatch(s):\n        return \"nonfinite\"\n    if not NUM.fullmatch(s):\n        return \"invalid_numeric\"\n    try:\n        return None if Decimal(s).is_finite() else \"nonfinite\"\n    except InvalidOperation:\n        return \"invalid_numeric\"\n\ndef audit(stream, numeric, chunk_rows, emit):\n    src=Lines(stream)\n    reader=csv.reader(src, strict=True)\n    totals={\"rows\":0,\"width_mismatch\":0,\"numeric_cells\":0,\"missing\":0,\"nonfinite\":0,\"invalid_numeric\":0,\n            \"parse_anomalies\":0,\"encoding_anomalies\":0,\"limit_anomalies\":0}\n    chunk=0; count=0; digest=hashlib.sha256(); schema_digest=None; status=\"complete\"; reason=None\n    def flush():\n        nonlocal chunk,count,digest\n        if count:\n            chunk+=1\n            emit({\"type\":\"chunk\",\"index\":chunk,\"rows\":count,\"sha256\":digest.hexdigest()})\n            count=0; digest=hashlib.sha256()\n    try:\n        src.begin()\n        header=next(reader,None)\n        if header is None:\n            status=\"refused\";reason=\"missing_header\"\n        elif not header or any(not x for x in header) or len(header)>MAX_COLUMNS or len(set(header))!=len(header):\n            status=\"refused\";reason=\"invalid_header\"\n        elif len(set(numeric))!=len(numeric) or not set(numeric)<=set(header):\n            status=\"refused\";reason=\"invalid_numeric_columns\"\n        else:\n            schema_digest=hashlib.sha256(json.dumps(header,ensure_ascii=True,separators=(\",\",\":\")).encode()).hexdigest()\n            indices=[header.index(n) for n in numeric]\n            width=len(header)\n            while True:\n                src.begin()\n                row=next(reader,None)\n                if row is None:\n                    break\n                totals[\"rows\"]+=1\n                # Fingerprint complete parsed records, including malformed-width rows.\n                encoded=json.dumps(row,ensure_ascii=True,separators=(\",\",\":\")).encode()\n                digest.update(len(encoded).to_bytes(8,\"big\"));digest.update(encoded)\n                count+=1\n                if len(row)!=width:\n                    totals[\"width_mismatch\"]+=1\n                else:\n                    for i in indices:\n                        totals[\"numeric_cells\"]+=1\n                        key=category(row[i])\n                        if key:\n                            totals[key]+=1\n                if count==chunk_rows:\n                    flush()\n    except csv.Error:\n        status=\"partial\";reason=\"csv_parse\";totals[\"parse_anomalies\"]+=1\n    except UnicodeDecodeError:\n        status=\"partial\";reason=\"utf8\";totals[\"encoding_anomalies\"]+=1\n    except LimitError:\n        status=\"partial\";reason=\"record_limit\";totals[\"limit_anomalies\"]+=1\n    flush()\n    emit({\"type\":\"summary\",\"status\":status,\"reason\":reason,\"complete\":status==\"complete\",\n          \"header_sha256\":schema_digest,\"chunk_rows\":chunk_rows,\"chunks\":chunk,\n          \"physical_lines_read\":src.lines,\"bytes_read\":src.total,**totals})\n    return 0 if status==\"complete\" else 2\n\ndef main():\n    ap=argparse.ArgumentParser(description=__doc__)\n    ap.add_argument(\"--numeric\",action=\"append\",default=[],metavar=\"COLUMN\",help=\"exact header label, repeat\")\n    ap.add_argument(\"--chunk-rows\",type=int,default=10000)\n    a=ap.parse_args()\n    if not 1<=a.chunk_rows<=1000000 or len(a.numeric)>MAX_COLUMNS:\n        ap.error(\"chunk rows 1..1000000; at most 1024 declared columns\")\n    csv.field_size_limit(MAX_RECORD_BYTES)\n    return audit(sys.stdin.buffer,a.numeric,a.chunk_rows,\n                 lambda d:print(json.dumps(d,sort_keys=True,separators=(\",\",\":\")),flush=True))\nif __name__==\"__main__\":\n    sys.exit(main())\n"

def candidate():
    exact=PINNED_SOURCE.encode("utf-8")
    if hashlib.sha256(exact).hexdigest()!=SOURCE_SHA:
        raise ValueError("pinned AQ03 source mismatch")
    module=types.ModuleType("pinned_aq03")
    exec(compile(exact,"<reviewed-aq03>","exec"),module.__dict__)
    return module

class Meter:
    """Hash bytes returned to the parser, not underlying buffer prefetch."""
    def __init__(self,stream):
        self.stream=stream
        self.sha=hashlib.sha256()
        self.count=0
        self.eof=False
    def update(self,b):
        if b:
            self.sha.update(b)
            self.count+=len(b)
        else:
            self.eof=True
        return b
    def readline(self,n):
        return self.update(self.stream.readline(n))
    def drain(self):
        while not self.eof:
            self.update(self.stream.read(65536))

def compact(o):
    return json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")

def custody(stream, numeric, chunk_rows, drain_tail, emit):
    m=Meter(stream)
    c=candidate()
    csv.field_size_limit(c.MAX_RECORD_BYTES)
    config=hashlib.sha256(compact({"numeric":numeric,"chunk_rows":chunk_rows,
       "source_commit":SOURCE_COMMIT,"source_sha256":SOURCE_SHA})).hexdigest()
    summary=None
    def logical(record):
        nonlocal summary
        if record.get("type")=="summary":
            summary=record
        emit(record)
    rc=c.audit(m,numeric,chunk_rows,logical)
    if summary is None or summary["bytes_read"]!=m.count:
        raise RuntimeError("logical byte count disagreement")
    parser_count=m.count
    parser_sha=m.sha.hexdigest()
    parser_eof=m.eof
    # Do not consume trailing data after parse refusal unless the caller asks.
    if drain_tail:
        m.drain()
    full=m.eof
    emit({"type":"byte_custody","schema":"AQ03-V2-byte-custody-1",
      "source_commit":SOURCE_COMMIT,"source_sha256":SOURCE_SHA,
      "config_sha256":config,"parser_bytes":parser_count,"parser_sha256":parser_sha,
      "parser_eof_observed":parser_eof,"hashed_bytes":m.count,"hashed_sha256":m.sha.hexdigest(),
      "scope":"whole_input" if full else "delivered_prefix","eof_observed":full,
      "drain_tail_requested":drain_tail,"tail_bytes_hashed":m.count-parser_count,
      "logical_status":summary["status"],"logical_reason":summary["reason"],
      "logical_complete":summary["complete"]})
    return rc

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--numeric",action="append",default=[],metavar="COLUMN")
    p.add_argument("--chunk-rows",type=int,default=10000)
    p.add_argument("--drain-tail",action="store_true",help="hash remaining stdin through EOF after logical refusal; no additional parsing")
    a=p.parse_args()
    if not 1<=a.chunk_rows<=1000000 or len(a.numeric)>1024:
        p.error("chunk rows 1..1000000; at most 1024 declared columns")
    try:
        return custody(sys.stdin.buffer,a.numeric,a.chunk_rows,a.drain_tail,
                       lambda d:print(compact(d).decode("ascii"),flush=True))
    except (OSError,ValueError,RuntimeError):
        print("custody unavailable: source integrity or I/O failure",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
