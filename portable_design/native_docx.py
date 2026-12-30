"""Create editable local report from bounded literal text. No files or links supplied."""
import io
def clean(v,limit):
 if type(v)is not str or not v.strip() or len(v)>limit or any(ord(c)<32 and c not in '\n\t' or 0xD800<=ord(c)<=0xDFFF or ord(c) in (0xfffe,0xffff) for c in v):raise ValueError("text bounds")
 return v
def report(a):
 if type(a)is not dict or set(a)!={"title","sections"}:raise ValueError("fields")
 title=clean(a["title"],120)
 sections=a["sections"]
 if type(sections)is not list or not 1<=len(sections)<=20:raise ValueError("sections")
 prepared=[];characters=len(title)
 for x in sections:
  if type(x)is not dict or set(x)!={"heading","paragraphs"}:raise ValueError("section fields")
  heading=clean(x["heading"],120)
  ps=x["paragraphs"]
  if type(ps)is not list or not 1<=len(ps)<=12:raise ValueError("paragraphs")
  pars=[clean(v,2000) for v in ps];characters+=len(heading)+sum(map(len,pars))
  if characters>24000:raise ValueError("document bound")
  prepared.append((heading,pars))
 from docx import Document
 from docx.shared import Pt
 d=Document();d.core_properties.title=title;d.core_properties.author="Pocket to Infinity"
 normal=d.styles["Normal"];normal.font.name="Calibri";normal.font.size=Pt(11)
 d.add_heading(title,0)
 for h,pars in prepared:
  d.add_heading(h,1)
  for p in pars:d.add_paragraph(p)
 out=io.BytesIO();d.save(out);raw=out.getvalue()
 if len(raw)>500000:raise ValueError("artifact bound")
 return raw
