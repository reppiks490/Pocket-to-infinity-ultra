"""L13: bounded offline static data dictionary from contracts and L06 column summaries."""
import hashlib
import html
import json
import sys
import unicodedata

MAX_BYTES = 262_144
MAX_FIELDS = 128
MAX_DENOMINATOR = 1_000_000_000
HEADERS = ("Field name","Declared type","Description","Unit","Contract required",
           "Observed required","Observed non-null","Absent","Null","Observed")
FIELD_KEYS = frozenset(("name","type","description","required"))
COUNT_KEYS = frozenset(("column","denominator","absent","null","observed"))
EXPLANATION = (
    "Contract required is a supplied declaration. Observed required means the key was present in every supplied row, "
    "including explicit null. Observed non-null means a non-null value was present in every supplied row. "
    "Neither observation proves a contract, future completeness, or declared type validity."
)
ERROR = '{"error":{"code":"INVALID_INPUT","message":"Expected a bounded dictionary and conserving column counts."}}'


def _text(value, max_bytes, *, nonempty=False):
    if type(value) is not str or (nonempty and not value.strip()) or len(value) > max_bytes:
        raise ValueError("invalid text")
    if any(unicodedata.category(ch) in ("Cc","Cf","Cs","Zl","Zp") for ch in value):
        raise ValueError("control or nonportable text")
    if len(value.encode("utf-8", "strict")) > max_bytes:
        raise ValueError("text exceeds byte bound")
    return value


def _count(value):
    if type(value) is not int or not 0 <= value <= MAX_DENOMINATOR:
        raise ValueError("invalid count")
    return value


def _rows(fields, column_counts):
    if (type(fields) is not list or not 1 <= len(fields) <= MAX_FIELDS or
            type(column_counts) is not list or len(column_counts) != len(fields)):
        raise ValueError("fields and count summaries must align")
    data, seen = {}, set()
    denominator = None
    for c in column_counts:
        if type(c) is not dict or not COUNT_KEYS <= c.keys() <= COUNT_KEYS | {"unobserved"}:
            raise ValueError("invalid count fields")
        name = _text(c["column"],128,nonempty=True)
        if name in data:
            raise ValueError("duplicate count column")
        n,a,z,o = [_count(c[k]) for k in ("denominator","absent","null","observed")]
        if n != a+z+o or ("unobserved" in c and _count(c["unobserved"]) != a+z):
            raise ValueError("count conservation failed")
        if denominator is not None and n != denominator:
            raise ValueError("denominators must describe one snapshot")
        denominator = n
        data[name] = (n,a,z,o)
    rows=[]
    for f in fields:
        if type(f) is not dict or not FIELD_KEYS <= f.keys() <= FIELD_KEYS | {"unit"}:
            raise ValueError("invalid field metadata")
        name = _text(f["name"],128,nonempty=True)
        if name in seen or name not in data:
            raise ValueError("duplicate or unmatched field")
        seen.add(name)
        if type(f["required"]) is not bool:
            raise ValueError("required must be boolean")
        n,a,z,o = data[name]
        rows.append({
            "name":name,"type":_text(f["type"],128,nonempty=True),
            "description":_text(f["description"],4096,nonempty=True),
            "unit":_text(f.get("unit",""),128),
            "contract_required":f["required"],"observed_required":a==0 if n else None,
            "observed_nonnull":o==n if n else None,"denominator":n,
            "absent":a,"null":z,"observed":o,
        })
    return rows, denominator


def _label(value):
    return "Not observed (no rows)" if value is None else "Yes" if value else "No"


def _cells(row):
    n=row["denominator"]
    return (row["name"],row["type"],row["description"],row["unit"] or "Not specified",
            *[_label(row[k]) for k in ("contract_required","observed_required","observed_nonnull")],
            *[f"{row[k]} / {n}" for k in ("absent","null","observed")])


def _sha(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def render(fields, column_counts):
    """Render an accessible static HTML document and tabular plain text receipt."""
    rows, n = _rows(fields,column_counts)
    caption=f"Declared fields and observed availability ({n} supplied rows)"
    table_rows=[]
    text_rows=[]
    for row in rows:
        cells=_cells(row)
        escaped=[html.escape(v,quote=True) for v in cells]
        table_rows.append('<tr><th scope="row">'+escaped[0]+'</th>'+
                          ''.join('<td>'+v+'</td>' for v in escaped[1:])+'</tr>')
        text_rows.append("\t".join(cells))
    page=(
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<title>Data dictionary</title></head><body><main><h1>Data dictionary</h1>'
        '<p>'+html.escape(EXPLANATION)+'</p><table><caption>'+html.escape(caption)+'</caption>'
        '<thead><tr>'+''.join('<th scope="col">'+html.escape(h)+'</th>' for h in HEADERS)+'</tr></thead>'
        '<tbody>'+''.join(table_rows)+'</tbody></table></main></body></html>\n'
    )
    plain="\n".join(["Data dictionary",caption,EXPLANATION,"\t".join(HEADERS),*text_rows])+"\n"
    return {"schema":"pocket.lattice.l13.data_dictionary.v1",
            "scope":"supplied_contract_and_column_counts_only",
            "field_count":len(rows),"denominator":n,"count_conservation_verified":True,
            "rows":rows,"html":page,"html_sha256":_sha(page),"text":plain,"text_sha256":_sha(plain)}


def _object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key]=value
    return result


def _integer(token):
    if len(token)>11:
        raise ValueError("oversize count")
    return _count(int(token))


def _reject(_):
    raise ValueError("invalid JSON number")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:
        raise ValueError("request exceeds limit")
    parsed=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                      parse_int=_integer,parse_float=_reject,parse_constant=_reject)
    if type(parsed) is not dict or parsed.keys()!={"fields","column_counts"}:
        raise ValueError("unexpected envelope")
    return parsed


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        report=render(**decode(raw))
        report["request_sha256"]=hashlib.sha256(raw).hexdigest()
        encoded=json.dumps(report,sort_keys=True,ensure_ascii=True,
                           allow_nan=False,separators=(",",":"))
    except (ValueError,RecursionError,OverflowError):
        print(ERROR,file=sys.stderr)
        return 2
    print(encoded)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
