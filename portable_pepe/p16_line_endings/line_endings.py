"""Lossless logical line interchange for Unicode plain text."""
import json,re,sys
ENDINGS={"CRLF":"\r\n","CR":"\r","LF":"\n","NEL":"\u0085","LS":"\u2028","PS":"\u2029","NONE":""}
REVERSE={v:k for k,v in ENDINGS.items()}
BREAKS=re.compile(r"\r\n|[\r\n\u0085\u2028\u2029]")
def validate_text(text):
    if type(text) is not str or len(text)>65536:raise ValueError()
    text.encode("utf-8","strict")
def split(text):
    validate_text(text)
    rows=[];start=0
    for m in BREAKS.finditer(text):
        if len(rows)>=4095:raise ValueError()
        rows.append({"text":text[start:m.start()],"ending":REVERSE[m.group(0)]})
        start=m.end()
    rows.append({"text":text[start:],"ending":"NONE"})
    return {"rows":rows,"normalized_lf":"\n".join(row["text"] for row in rows),"changed":any(r["ending"] not in ("NONE","LF") for r in rows)}
def restore(rows):
    if type(rows) is not list or not 1<=len(rows)<=4096:raise ValueError()
    parts=[]
    for i,row in enumerate(rows):
        if type(row) is not dict or set(row)!={"text","ending"}:raise ValueError()
        text,ending=row["text"],row["ending"]
        validate_text(text)
        if BREAKS.search(text) or type(ending) is not str or ending not in ENDINGS or (ending=="NONE")!=(i==len(rows)-1):raise ValueError()
        parts.append(text+ENDINGS[ending])
    raw="".join(parts);validate_text(raw)
    # Adjacent CR/LF may be a noncanonical representation of one break.
    if split(raw)["rows"]!=rows:raise ValueError()
    return {"text":raw}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        obj=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)
        if type(obj) is not dict:raise ValueError()
        if set(obj)=={"text"}:result=split(obj["text"])
        elif set(obj)=={"rows"}:result=restore(obj["rows"])
        else:raise ValueError()
        print(json.dumps(result,ensure_ascii=True,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
