"""Independent synthetic text span, provenance and ambiguity controls."""
import hashlib,json
from pathlib import Path
PIN="f686be0f34fa3fbc8d6c4a559a783e3eb735712e8d8ed71be92bd8edcbf49f9d"
assert hashlib.sha256(Path(__file__).with_name("study_evidence.py").read_bytes()).hexdigest()==PIN
from study_evidence import audit
pages={1:"🧪 Note: alpha\t\r\n beta! End.",2:"Duplicate token.",3:"Duplicate token.",4:"aaaa",5:"No matching span.  12/80 units."}
sources=[{"id":"s","title":"Synthetic notebook","pages":[{"page":k,"text":v} for k,v in pages.items()]}]
def claim(cid,quote,**k):return dict(id=cid,source_id="s",claim="Synthetic observation",quote=quote,**k)
claims=[claim("exact","Note:",page=1),claim("space","alpha beta!",page=1),claim("dup","Duplicate token."),claim("one","Duplicate token.",page=2),claim("overlap","aa",page=4),claim("missing","absent",page=1),claim("page","absent",page=99),dict(claim("source","absent"),source_id="other"),claim("clipped","2/80",page=5,check_rate=True)]
expected=[("exact",1,2,7),("normalized",1,8,22),("ambiguous",None,None,None),("exact",2,0,16),("ambiguous",4,None,None),("not_found",1,None,None),("missing_page",99,None,None),("missing_source",None,None,None),("exact",5,20,24)]
# Explicit offsets are independent Python codepoint offsets, not UTF-8 offsets.
res=audit(sources,claims)
out=[]
for c,r,e in zip(claims,res,expected):
 status,page,start,end=e
 assert (r["status"],r["page"],r["start"],r["end"])==e,(c["id"],r,e)
 if start is not None:
  raw=pages[page];span=raw[start:end]
  assert r["span_sha256"]==hashlib.sha256(span.encode()).hexdigest()
  assert r["page_sha256"]==hashlib.sha256(raw.encode()).hexdigest()
 else:assert r["span_sha256"] is None and r["page_sha256"] is None
 out.append(dict(id=c["id"],status=status,page=page,start=start,end=end,span_sha256=r["span_sha256"],page_sha256=r["page_sha256"],rate_status=r["rate_status"]))
assert res[-1]["rate_status"]=="unresolved"
rev=audit([dict(sources[0],pages=list(reversed(sources[0]["pages"])))],list(reversed(claims)))
assert list(reversed(rev))==res
assert res[0]["start"]!=len(pages[1][:res[0]["start"]].encode())
print(json.dumps(dict(source_sha256=PIN,cases=out,reverse_exact=True,byte_offset_alternative_disconfirmed=True,grade="actual isolated supplied synthetic span evidence, not authenticity or scientific validation"),indent=2,sort_keys=True))
