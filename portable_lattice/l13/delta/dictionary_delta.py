"""L13-B: accessible static delta over two explicitly validated dictionaries."""
from fractions import Fraction
import hashlib
import html
import json
import sys

from portable_lattice.l13.dictionary_renderer import render as render_dictionary

MAX_BYTES=524_288
MAX_OUTPUT_BYTES=8*1024*1024
METADATA=("type","unit","description","required")
METRICS={"absent":"absent","null":"null","nonnull":"observed"}
ERROR='{"error":{"code":"INVALID_INPUT","message":"Expected two bounded valid dictionary snapshots."}}'


def _check(condition):
    if not condition:
        raise ValueError("invalid dictionary delta request")


def _stable(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _snapshot(obj):
    _check(type(obj) is dict and obj.keys()=={"fields","column_counts"})
    # Each side is independently validated by the exact original renderer.
    report=render_dictionary(**obj)
    original={f["name"]:f for f in obj["fields"]}
    fields={}
    for row in report["rows"]:
        name=row["name"]
        metadata={"type":row["type"],"unit":{"declared":"unit" in original[name],"value":row["unit"]},
                  "description":row["description"],"required":row["contract_required"]}
        fields[name]={"declared":metadata,"observed":row}
    digest=hashlib.sha256(_stable(report)).hexdigest()
    return fields,report["denominator"],digest


def _observation(row,key):
    if row is None:
        return {"availability":"field_unavailable","count":None,"denominator":None,"fraction":None}
    observation=row["observed"]
    n=observation["denominator"];count=observation[key]
    fraction=Fraction(count,n) if n else None
    return {"availability":"available" if n else "no_rows","count":count,"denominator":n,
            "fraction":None if fraction is None else {"numerator":fraction.numerator,"denominator":fraction.denominator}}


def _direction(b,a):
    if b["fraction"] is None or a["fraction"] is None:
        return "unavailable"
    l,r=[Fraction(x["fraction"]["numerator"],x["fraction"]["denominator"]) for x in (b,a)]
    return "increased" if r>l else "decreased" if r<l else "unchanged"


def _label(v):
    return "Yes" if v is True else "No" if v is False else "Not observed (no rows)"


def _metadata_cells(value):
    if value is None:
        return ["Field unavailable"]*4
    unit=value["unit"]
    return [value["type"],
            ("Not declared" if not unit["declared"] else "Declared empty" if not unit["value"] else unit["value"]),
            value["description"],_label(value["required"])]


def _rate_cell(obj):
    if obj["availability"]=="field_unavailable":
        return "Field unavailable"
    if obj["availability"]=="no_rows":
        return "No rows (0 / 0; rate unavailable)"
    f=obj["fraction"]
    return f'{obj["count"]} / {obj["denominator"]} (exact fraction {f["numerator"]}/{f["denominator"]})'


def _table(caption,headers,rows):
    e=lambda value:html.escape(value,quote=True)
    head=''.join('<th scope="col">'+e(h)+'</th>' for h in headers)
    body=''.join('<tr><th scope="row">'+e(row[0])+'</th>'+
                 ''.join('<td>'+e(v)+'</td>' for v in row[1:])+'</tr>' for row in rows)
    markup='<table><caption>'+e(caption)+'</caption><thead><tr>'+head+'</tr></thead><tbody>'+body+'</tbody></table>'
    plain="\n".join([caption,"\t".join(headers),*["\t".join(row) for row in rows]])
    return markup,plain


def render(before,after):
    left,bn,bhash=_snapshot(before)
    right,an,ahash=_snapshot(after)
    counts={"common":0,"introduced":0,"removed":0}
    fields=[];declared_rows=[];observed_rows=[]
    for name in sorted(set(left)|set(right)):
        b,a=left.get(name),right.get(name)
        status="introduced" if b is None else "removed" if a is None else "common"
        counts[status]+=1
        d0=b["declared"] if b is not None else None
        d1=a["declared"] if a is not None else None
        changed=[k for k in METADATA if d0[k]!=d1[k]] if status=="common" else []
        metrics={}
        for label,key in METRICS.items():
            v0,v1=_observation(b,key),_observation(a,key)
            metrics[label]={"before":v0,"after":v1,"direction":_direction(v0,v1)}
            observed_rows.append([name,status,label,_rate_cell(v0),_rate_cell(v1),metrics[label]["direction"]])
        fields.append({"field":name,"status":status,"declared_before":d0,"declared_after":d1,
                       "declared_changed_fields":changed,
                       "observed_required_before":b["observed"]["observed_required"] if b else None,
                       "observed_required_after":a["observed"]["observed_required"] if a else None,
                       "observed_metrics":metrics})
        declared_rows.append([name,status,(", ".join(changed) if changed else
                                           "No declaration changed" if status=="common" else "Not comparable"),
                              *_metadata_cells(d0),*_metadata_cells(d1)])
    decl=_table("Declared metadata — literal field IDs",
                ("Field","Field status","Changed metadata","Before type","Before unit","Before description",
                 "Before required","After type","After unit","After description","After required"),declared_rows)
    obs=_table("Observed availability — supplied counts and exact fractions",
               ("Field","Field status","Metric","Before","After","Direction"),observed_rows)
    note=("Declared metadata changes are separate from observed availability. Field unavailable is not a zero rate. "
          "No rows means no observed rate. Contract required and observed presence are separate. "
          "No inferred type validity, schema migration authorization, or source completeness.")
    title="Dictionary comparison"
    e=lambda s:html.escape(s,quote=True)
    page=('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>'+title+'</title></head><body>'
          '<main><h1>'+title+'</h1><p>'+e(note)+'</p><h2>Declared metadata</h2>'+decl[0]+
          '<h2>Observed availability</h2>'+obs[0]+'</main></body></html>\n')
    plain="\n".join([title,note,decl[1],obs[1]])+"\n"
    _check(len(page.encode("utf-8"))+len(plain.encode("utf-8"))<=MAX_OUTPUT_BYTES)
    return {"schema":"pocket.lattice.l13-b.accessible_dictionary_delta.v1",
            "scope":"supplied_dictionary_snapshots_only","migration_authorized":False,
            "declared_type_validity_verified":False,"source_completeness_verified":False,
            "before_denominator":bn,"after_denominator":an,
            "validated_before_renderer_sha256":bhash,"validated_after_renderer_sha256":ahash,
            "counts":counts,"fields":fields,"html":page,"text":plain,
            "html_sha256":_sha(page),"text_sha256":_sha(plain)}


def _object(pairs):
    obj={}
    for k,v in pairs:
        _check(k not in obj)
        obj[k]=v
    return obj


def _integer(token):
    _check(len(token)<=11)
    return int(token)


def _reject(_):
    raise ValueError("unexpected numeric input")


def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_BYTES)
    value=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                     parse_int=_integer,parse_float=_reject,parse_constant=_reject)
    _check(type(value) is dict and value.keys()=={"before","after"})
    result=render(**value)
    result["request_sha256"]=hashlib.sha256(raw).hexdigest()
    return result


def main():
    try:
        payload=_stable(run(sys.stdin.buffer.read(MAX_BYTES+1)))
        _check(len(payload)<=MAX_OUTPUT_BYTES*2)
    except (ValueError,RecursionError,OverflowError,TypeError):
        print(ERROR,file=sys.stderr)
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
