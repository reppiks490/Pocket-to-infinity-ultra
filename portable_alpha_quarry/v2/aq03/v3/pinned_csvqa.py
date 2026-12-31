"""Streaming CSV quality receipts; outputs NDJSON and never emits cells."""
import argparse
import csv
import hashlib
import json
import re
import sys
from decimal import Decimal, InvalidOperation

MAX_RECORD_BYTES = 262144
MAX_LINE_BYTES = 65536
MAX_COLUMNS = 1024
NUM = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
SPECIAL = re.compile(r"[+-]?(?:nan|snan|inf|infinity)",re.IGNORECASE|re.ASCII)

class LimitError(Exception):
    pass

class Lines:
    """Byte-bounded UTF-8 physical lines and per-logical-record budget."""
    def __init__(self, stream):
        self.stream = stream
        self.total = 0
        self.record = 0
        self.lines = 0
    def __iter__(self):
        return self
    def __next__(self):
        b=self.stream.readline(MAX_LINE_BYTES+1)
        if not b:
            raise StopIteration
        self.total += len(b)
        self.record += len(b)
        self.lines += 1
        if len(b)>MAX_LINE_BYTES or self.record>MAX_RECORD_BYTES:
            raise LimitError
        text=b.decode("utf-8")
        if self.lines==1:
            text=text.removeprefix("\ufeff")
        return text
    def begin(self):
        self.record=0

def category(s):
    s=s.strip(" \t")
    if not s:
        return "missing"
    if SPECIAL.fullmatch(s):
        return "nonfinite"
    if not NUM.fullmatch(s):
        return "invalid_numeric"
    try:
        return None if Decimal(s).is_finite() else "nonfinite"
    except InvalidOperation:
        return "invalid_numeric"

def audit(stream, numeric, chunk_rows, emit):
    src=Lines(stream)
    reader=csv.reader(src, strict=True)
    totals={"rows":0,"width_mismatch":0,"numeric_cells":0,"missing":0,"nonfinite":0,"invalid_numeric":0,
            "parse_anomalies":0,"encoding_anomalies":0,"limit_anomalies":0}
    chunk=0; count=0; digest=hashlib.sha256(); schema_digest=None; status="complete"; reason=None
    def flush():
        nonlocal chunk,count,digest
        if count:
            chunk+=1
            emit({"type":"chunk","index":chunk,"rows":count,"sha256":digest.hexdigest()})
            count=0; digest=hashlib.sha256()
    try:
        src.begin()
        header=next(reader,None)
        if header is None:
            status="refused";reason="missing_header"
        elif not header or any(not x for x in header) or len(header)>MAX_COLUMNS or len(set(header))!=len(header):
            status="refused";reason="invalid_header"
        elif len(set(numeric))!=len(numeric) or not set(numeric)<=set(header):
            status="refused";reason="invalid_numeric_columns"
        else:
            schema_digest=hashlib.sha256(json.dumps(header,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
            indices=[header.index(n) for n in numeric]
            width=len(header)
            while True:
                src.begin()
                row=next(reader,None)
                if row is None:
                    break
                totals["rows"]+=1
                # Fingerprint complete parsed records, including malformed-width rows.
                encoded=json.dumps(row,ensure_ascii=True,separators=(",",":")).encode()
                digest.update(len(encoded).to_bytes(8,"big"));digest.update(encoded)
                count+=1
                if len(row)!=width:
                    totals["width_mismatch"]+=1
                else:
                    for i in indices:
                        totals["numeric_cells"]+=1
                        key=category(row[i])
                        if key:
                            totals[key]+=1
                if count==chunk_rows:
                    flush()
    except csv.Error:
        status="partial";reason="csv_parse";totals["parse_anomalies"]+=1
    except UnicodeDecodeError:
        status="partial";reason="utf8";totals["encoding_anomalies"]+=1
    except LimitError:
        status="partial";reason="record_limit";totals["limit_anomalies"]+=1
    flush()
    emit({"type":"summary","status":status,"reason":reason,"complete":status=="complete",
          "header_sha256":schema_digest,"chunk_rows":chunk_rows,"chunks":chunk,
          "physical_lines_read":src.lines,"bytes_read":src.total,**totals})
    return 0 if status=="complete" else 2

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--numeric",action="append",default=[],metavar="COLUMN",help="exact header label, repeat")
    ap.add_argument("--chunk-rows",type=int,default=10000)
    a=ap.parse_args()
    if not 1<=a.chunk_rows<=1000000 or len(a.numeric)>MAX_COLUMNS:
        ap.error("chunk rows 1..1000000; at most 1024 declared columns")
    csv.field_size_limit(MAX_RECORD_BYTES)
    return audit(sys.stdin.buffer,a.numeric,a.chunk_rows,
                 lambda d:print(json.dumps(d,sort_keys=True,separators=(",",":")),flush=True))
if __name__=="__main__":
    sys.exit(main())
