"""Exact official Rust stable error-code index link; no page body or compiler claim."""
import re
ROOT='https://doc.rust-lang.org/stable/error_codes/'
def project(a,html):
 if not isinstance(html,str) or len(html.encode('utf-8'))>150000 or '<title>Rust error codes index - Error codes index</title>' not in html:raise ValueError('index shape')
 rows=re.findall(r'<a href="\./(E[0-9]{4})\.html">(E[0-9]{4})</a>',html)
 if len(rows)<100 or any(x!=y for x,y in rows):raise ValueError('index identity')
 code=a['code'];found=any(x==code for x,y in rows)
 return {'code':code,'edition':'stable_channel_observed','found':found,'documentation_url':ROOT+code+'.html' if found else None,'scope':'OFFICIAL_ERROR_INDEX_LINK_NOT_COMPILER_AVAILABILITY'}
