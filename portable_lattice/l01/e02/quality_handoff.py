"""E02: fixed, offline data-quality-to-document pipeline with exact receipts."""
import hashlib
import json
import re
import sys
from pathlib import Path

MAX_BYTES=2*1024*1024
MAX_OUTPUT_BYTES=4*1024*1024
MAX_FIELDS=32
ROOT=Path(__file__).resolve().parents[3]
L20_SHA256="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
SOURCE_PINS={
    "portable_lattice/l01/schema_drift.py":"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9",
    "portable_lattice/l06/missingness.py":"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7",
    "portable_lattice/l13/dictionary_renderer.py":"1abcb9bf5e62c6db9bf69426bf829c345b518c9e519e9ffcf81af0a8c960ab2c",
    "portable_lattice/l14/inert_table.py":"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a",
    "portable_lattice/l16/quarantine.py":"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0",
}
SOURCE_SIZES={
    "portable_lattice/l01/schema_drift.py":6188,
    "portable_lattice/l06/missingness.py":6459,
    "portable_lattice/l13/dictionary_renderer.py":6759,
    "portable_lattice/l14/inert_table.py":6389,
    "portable_lattice/l16/quarantine.py":4694,
}
INPUT_ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected a valid bounded E02 request."}}\n'
INTEGRITY_ERROR=b'{"error":{"code":"INTEGRITY_FAILURE","message":"Pinned source or stage invariant failed."}}\n'
TABLE_HEADERS=["field_name","declared_type","unit","contract_required","observed_required",
               "observed_nonnull","denominator","absent","null","observed","unobserved"]


def stable(value):
    """Canonical receipt JSON: sorted keys, compact, ASCII; no newline."""
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_source_pins():
    """Check fixed dependency paths from the extraction/checkout root."""
    for path,expected in SOURCE_PINS.items():
        file=ROOT/path
        if (not file.is_file() or file.resolve()!=file or file.stat().st_size!=SOURCE_SIZES[path]
                or digest(file.read_bytes())!=expected):
            raise RuntimeError("pinned source mismatch")
    return dict(SOURCE_PINS)


def _require(ok):
    if not ok:
        raise RuntimeError("stage invariant failed")


def _receipt(input_bytes,input_format,output,projection=None):
    # Hash the complete actual component result, even when output is projected.
    result=output if projection is None else projection
    return {"input_sha256":digest(input_bytes),"input_format":input_format,
            "output_sha256":digest(stable(output)),"output_format":"e02_canonical_json",
            "output_disclosed":projection is None,"result_sha256":digest(stable(result)),
            "result":result}


def _object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:
            raise ValueError("duplicate object key")
        obj[key]=value
    return obj


def _number(_):
    raise ValueError("unexpected numeric JSON token")


def _decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:
        raise ValueError("invalid envelope size")
    obj=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                   parse_int=_number,parse_float=_number,parse_constant=_number)
    if type(obj) is not dict or set(obj)!={"before_jsonl","after_jsonl","fields"}:
        raise ValueError("unexpected envelope")
    if any(type(obj[k]) is not str for k in ("before_jsonl","after_jsonl")):
        raise ValueError("JSONL inputs must be text")
    fields=obj["fields"]
    if type(fields) is not list or not 1<=len(fields)<=MAX_FIELDS:
        raise ValueError("field count outside limit")
    required={"name","type","description","required"}
    for field in fields:
        if type(field) is not dict or not required<=set(field)<=required|{"unit"}:
            raise ValueError("invalid contract fields")
        if any(type(field[k]) is not str for k in ("name","type","description")):
            raise ValueError("contract text required")
        if type(field["required"]) is not bool or ("unit" in field and type(field["unit"]) is not str):
            raise ValueError("invalid contract value")
    if len({f["name"] for f in fields})!=len(fields):
        raise ValueError("duplicate contract name")
    return obj


def _quarantine(text,quarantine):
    raw=text.encode("utf-8","strict")
    full=quarantine(raw)
    counts=full["counts"]
    accepted,rejected=full["accepted"],full["rejected"]
    _require(full["input_sha256"]==digest(raw) and
             counts["lines"]==counts["accepted"]+counts["rejected"] and
             counts["accepted"]==len(accepted) and counts["rejected"]==len(rejected))
    # Independently reproduce LF-only physical line boundaries, including separators.
    parts=raw.split(b"\n")
    lines=[p+b"\n" for p in parts[:-1]]
    if parts[-1]: lines.append(parts[-1])
    merged=sorted(accepted+rejected,key=lambda r:r["line"])
    _require(len(lines)==len(merged)==counts["lines"] and
             all(item["line"]==i and item["sha256"]==digest(line)
                 for i,(item,line) in enumerate(zip(merged,lines),1)))
    rows=[item["record"] for item in accepted]
    projection={"input_sha256":full["input_sha256"],"counts":counts,
                "accepted_line_hashes":[{"line":x["line"],"sha256":x["sha256"]} for x in accepted],
                "rejected":rejected,"accepted_payload_sha256":digest(stable(rows)),
                "line_count_and_hashes_verified":True}
    return rows,_receipt(raw,"utf8_jsonl",full,projection)


def _schema_invariants(schema,b,a):
    _require((schema["rows_before"],schema["rows_after"])==(len(b),len(a)))
    seen=set()
    for entry in schema["fields"]:
        _require(entry["field"] not in seen)
        seen.add(entry["field"])
        for side,n in (("before",len(b)),("after",len(a))):
            x=entry[side]
            _require(x["present"]+x["absent"]==n and
                     x["null"]+sum(x["types"].values())==x["present"])


def _missing_invariants(missing,schema,columns,a):
    n=len(a)
    _require(missing["row_count"]==n and missing["columns"]==columns and
             [x["column"] for x in missing["column_counts"]]==columns and
             sum(x["count"] for x in missing["patterns"])==n)
    schema_fields={x["field"]:x["after"] for x in schema["fields"]}
    counts={}
    for x in missing["column_counts"]:
        _require(x["denominator"]==n and x["absent"]+x["null"]+x["observed"]==n and
                 x["unobserved"]==x["absent"]+x["null"])
        ref=schema_fields.get(x["column"],{"absent":n,"null":0,"types":{}})
        _require((x["absent"],x["null"],x["observed"])==
                 (ref["absent"],ref["null"],sum(ref["types"].values())))
        counts[x["column"]]={"MISSING":x["absent"],"NULL":x["null"],"OBSERVED":x["observed"]}
    expected=[(left,right) for i,left in enumerate(columns) for right in columns[i+1:]]
    _require([(p["left"],p["right"]) for p in missing["pairs"]]==expected)
    for p in missing["pairs"]:
        matrix=p["states"]
        _require(p["denominator"]==n and
                 p["joint_missing"]+p["exactly_one_missing"]+p["both_observed"]==n and
                 p["joint_missing"]==sum(p["joint_missing_breakdown"].values()))
        for state in ("MISSING","NULL","OBSERVED"):
            _require(sum(matrix[state].values())==counts[p["left"]][state] and
                     sum(row[state] for row in matrix.values())==counts[p["right"]][state])


def _dictionary_invariants(dictionary,fields,counts):
    _require(dictionary["count_conservation_verified"] is True and
             dictionary["field_count"]==len(fields)==len(dictionary["rows"])==len(counts))
    _require(dictionary["html_sha256"]==digest(dictionary["html"].encode("utf-8")) and
             dictionary["text_sha256"]==digest(dictionary["text"].encode("utf-8")))
    for row,field,count in zip(dictionary["rows"],fields,counts):
        n=count["denominator"]
        _require(dictionary["denominator"]==n and
                 (row["name"],row["type"],row["description"],row["unit"],row["contract_required"])==
                 (field["name"],field["type"],field["description"],field.get("unit",""),field["required"]) and
                 (row["denominator"],row["absent"],row["null"],row["observed"])==
                 (n,count["absent"],count["null"],count["observed"]) and
                 row["observed_required"] is (count["absent"]==0 if n else None) and
                 row["observed_nonnull"] is (count["observed"]==n if n else None))


def _table(dictionary):
    rows=[]
    for row in dictionary["rows"]:
        rows.append([row["name"],row["type"],row["unit"],row["contract_required"],
                     row["observed_required"],row["observed_nonnull"],row["denominator"],
                     row["absent"],row["null"],row["observed"],row["absent"]+row["null"]])
    return {"headers":list(TABLE_HEADERS),"rows":rows}


def run(raw):
    request=_decode(raw)
    pins=verify_source_pins()
    # These are fixed reviewed module imports, never chosen by caller data.
    from portable_lattice.l16.quarantine import quarantine
    from portable_lattice.l01.schema_drift import compare
    from portable_lattice.l06.missingness import report as missingness_report
    from portable_lattice.l13.dictionary_renderer import render
    from portable_lattice.l14.inert_table import encode,decode
    b,qb=_quarantine(request["before_jsonl"],quarantine)
    a,qa=_quarantine(request["after_jsonl"],quarantine)
    columns=[field["name"] for field in request["fields"]]
    schema=compare(b,a)
    _schema_invariants(schema,b,a)
    missing=missingness_report(a,columns)
    _missing_invariants(missing,schema,columns,a)
    dictionary=render(request["fields"],missing["column_counts"])
    _dictionary_invariants(dictionary,request["fields"],missing["column_counts"])
    table=_table(dictionary)
    encoded=encode(table)
    decoded=decode(**encoded)
    _require(stable(decoded)==stable(table) and
             encoded["manifest"]["table_sha256"]==digest(stable(table)) and
             encoded["manifest"]["transport_sha256"]==digest(encoded["transport"].encode("ascii")))
    _require(all(re.fullmatch(r"L14_[A-Za-z0-9_-]+",token)
                 for line in encoded["transport"].splitlines() for token in line.split(",")))
    result={"schema":"pocket.lattice.e02.data_quality_document_handoff.v1",
            "envelope_sha256":digest(raw),"source_pins":pins,"l20_source_zip_sha256":L20_SHA256,
            "observation_only":True,"external_completeness_verified":False,
            "declared_type_validity_verified":False,
            "coverage":{"partial_source_rows":bool(qb["result"]["counts"]["rejected"] or
                                                   qa["result"]["counts"]["rejected"]),
                        "no_accepted_rows":not b and not a,"no_before_rows":not b,"no_after_rows":not a},
            "stages":{"quarantine_before":qb,"quarantine_after":qa,
                      "schema_drift":_receipt(stable({"before":b,"after":a}),"e02_canonical_json",schema),
                      "missingness":_receipt(stable({"rows":a,"columns":columns}),"e02_canonical_json",missing),
                      "dictionary":_receipt(stable({"fields":request["fields"],"column_counts":missing["column_counts"]}),
                                             "e02_canonical_json",dictionary),
                      "inert_encode":_receipt(stable(table),"e02_canonical_json",encoded),
                      "inert_decode":_receipt(stable(encoded),"e02_canonical_json",decoded)},
            "verification":{"quarantine_line_hashes_verified":True,"schema_count_conservation":True,
                            "missingness_schema_counts_match":True,"pair_margins_verified":True,
                            "dictionary_counts_and_artifact_hashes_verified":True,"inert_roundtrip_exact":True}}
    if len(stable(result))>MAX_OUTPUT_BYTES:
        raise ValueError("result exceeds output bound")
    return result


def main():
    try:
        result=run(sys.stdin.buffer.read(MAX_BYTES+1))
        payload=stable(result)
    except (ValueError,OverflowError,RecursionError):
        sys.stderr.buffer.write(INPUT_ERROR)
        return 2
    except (RuntimeError,OSError,ImportError,KeyError,TypeError):
        sys.stderr.buffer.write(INTEGRITY_ERROR)
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
