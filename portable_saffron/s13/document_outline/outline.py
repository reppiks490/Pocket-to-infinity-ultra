"""Bounded, offline ATX heading inventory for simple Markdown documents."""
import hashlib
import json
import re
import sys
import unicodedata

LIMIT=262144
HEADING=re.compile(r"^ {0,3}(#{1,6})(?=[ \t]|$)(.*)$")
FENCE=re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CLOSE_HASH=re.compile(r"[ \t]+#+[ \t]*$")

def inventory(raw):
    if len(raw)>LIMIT:
        raise ValueError("input exceeds 262144 bytes")
    text=raw.decode("utf-8")
    if "\r" in text.replace("\r\n",""):
        raise ValueError("unsupported bare carriage return")
    if "\x00" in text:
        raise ValueError("NUL not supported")
    headings=[]
    findings=[]
    stack=[]
    seen=set()
    fence=None
    for number,line in enumerate(text.replace("\r\n","\n").split("\n"),1):
        match=FENCE.match(line)
        if fence:
            if match and match[1][0]==fence[0] and len(match[1])>=fence[1] and not match[2].strip():
                fence=None
            continue
        if match:
            fence=(match[1][0],len(match[1]))
            continue
        match=HEADING.match(line)
        if not match:
            continue
        level=len(match[1])
        title=CLOSE_HASH.sub("",match[2]).strip()
        while stack and stack[-1]["level"]>=level:
            stack.pop()
        parent=stack[-1] if stack else None
        parent_line=parent["line"] if parent else None
        if level>(parent["level"] if parent else 0)+1:
            findings.append({"kind":"level_jump","line":number})
        key=(parent_line,level,unicodedata.normalize("NFC",title).casefold())
        if key in seen:
            findings.append({"kind":"duplicate_sibling","line":number})
        seen.add(key)
        if not title:
            findings.append({"kind":"empty_title","line":number})
        node={"line":number,"level":level,"title":title,"parent_line":parent_line}
        headings.append(node)
        stack.append(node)
    if fence:
        raise ValueError("unclosed code fence")
    if not headings:
        findings.append({"kind":"no_headings","line":None})
    return {"schema":"saffron-outline-v1","input_sha256":hashlib.sha256(raw).hexdigest(),
            "headings":headings,"findings":findings}

def main():
    try:
        value=inventory(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError) as exc:
        print(json.dumps({"error":str(exc)}))
        return 2
    print(json.dumps(value,ensure_ascii=True,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
