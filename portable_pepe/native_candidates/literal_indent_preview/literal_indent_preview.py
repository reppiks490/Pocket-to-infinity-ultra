"""Preview leading ASCII tab expansion. Exact original Unicode and delimiters retained."""
import re
import hashlib
def preview(a):
    if type(a) is not dict or set(a)!={"text","tab_width"}:raise ValueError("expected text and tab width")
    text,width=a["text"],a["tab_width"]
    if type(text) is not str or len(text)>16384 or any(0xd800<=ord(c)<=0xdfff for c in text):raise ValueError("bounded Unicode scalar input required")
    if type(width) is not int or not 1<=width<=16:raise ValueError("tab width out of bounds")
    chunks=re.split(r"(\r\n|\r|\n|\u0085|\u2028|\u2029)",text)
    if len(chunks)>2049:raise ValueError("too many lines")
    output=[];edits=[];orig_offset=0;new_offset=0
    for i in range(0,len(chunks),2):
        line=chunks[i];end=chunks[i+1] if i+1<len(chunks) else ""
        prefix=re.match(r"[ \t]*",line).group();p=0;out=[]
        for c in prefix:
            n=width-p%width if c=="\t" else 1
            out.append(" "*n);p+=n
        indent="".join(out)
        if indent!=prefix:edits.append({"line":i//2+1,"original_start":orig_offset,"original_end":orig_offset+len(prefix),"new_start":new_offset,"new_end":new_offset+len(indent),"original_prefix":prefix,"replacement_prefix":indent})
        new=indent+line[len(prefix):]+end
        output.append(new);orig_offset+=len(line)+len(end);new_offset+=len(new)
    result="".join(output)
    return {"original":text,"preview":result,"edits":edits,"original_sha256":hashlib.sha256(text.encode()).hexdigest(),"preview_sha256":hashlib.sha256(result.encode()).hexdigest(),"offset_unit":"Unicode codepoints","note":"Only leading ASCII spaces/tabs expanded; interior tabs and Unicode preserved. Not a display-width or code-formatting claim."}
