"""Exact public Python module documentation index link lookup; no page body output."""
import re
ROOT="https://docs.python.org/3.12/"
def project(a,html):
 module=a['module']
 if not isinstance(html,str) or len(html.encode('utf-8'))>500000:raise ValueError("index size")
 title=re.search(r'<title>Python Module Index (?:&#8212;|—|&mdash;) Python (3\.12\.[0-9]+) documentation</title>',html)
 if not title:raise ValueError("unexpected documentation edition")
 rows=re.findall(r'<a href="(library/[A-Za-z0-9_.-]+\.html#module-[A-Za-z0-9_.-]+)"><code class="xref">([A-Za-z0-9_.-]+)</code></a>',html)
 matches=[link for link,name in rows if name==module and link.split('#module-',1)[1]==module]
 if len(set(matches))>1:raise ValueError("ambiguous module index")
 return {"module":module,"edition":title.group(1),"found":bool(matches),"documentation_url":ROOT+matches[0] if matches else None,"scope":"OFFICIAL_INDEX_LINK_NOT_RUNTIME_AVAILABILITY"}
