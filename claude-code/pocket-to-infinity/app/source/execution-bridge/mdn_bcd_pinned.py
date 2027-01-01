"""Read a small feature's compatibility metadata from one reviewed pinned public MDN BCD release."""
import re
PIN='ebfbddeb6b7afb4c0d958dddb61ac5473917c3c7'
ROOT='https://raw.githubusercontent.com/mdn/browser-compat-data/'+PIN+'/'
BROWSERS={'chrome','firefox','safari','edge','chrome_android','firefox_android','safari_ios'}
def plan(a):
 if type(a)is not dict or set(a)!={'kind','feature','browsers'}:raise ValueError('fields')
 k=a['kind'];f=a['feature'];b=a['browsers']
 if k not in ('api','css') or type(f)is not str or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,79}',f):raise ValueError('feature')
 if type(b)is not list or not 1<=len(b)<=5 or any(type(x)is not str or x not in BROWSERS for x in b) or len(set(b))!=len(b):raise ValueError('browsers')
 return ROOT+('api/' if k=='api' else 'css/properties/')+f+'.json'
def _valid_support(x):
 if not isinstance(x,dict) or 'version_added' not in x:return False
 for k in ('version_added','version_removed'):
  if k in x and not (x[k] is None or type(x[k]) is bool or type(x[k]) is str and 0<len(x[k])<=80):return False
 if 'partial_implementation' in x and type(x['partial_implementation']) is not bool:return False
 for k in ('prefix','alternative_name'):
  if k in x and (type(x[k]) is not str or len(x[k])>120):return False
 return True
def project(a,d):
 node=d['api'][a['feature']] if a['kind']=='api' else d['css']['properties'][a['feature']]
 comp=node['__compat'];support=comp['support'];rows={}
 for b in a['browsers']:
  v=support.get(b)
  if v=='mirror':rows[b]={'unresolved_mirror':True};continue
  if v is None:rows[b]={'missing':True};continue
  if isinstance(v,dict):v=[v]
  if not isinstance(v,list) or len(v)>10 or any(not _valid_support(x) for x in v):raise ValueError('compat shape')
  rows[b]=[{k:x[k] for k in ('version_added','version_removed','partial_implementation','prefix','alternative_name','flags') if k in x} for x in v]
 return {'release':'6.0.0','revision':PIN,'kind':a['kind'],'feature':a['feature'],'mdn_url':comp.get('mdn_url'),'support':rows,'scope':'HISTORICAL_METADATA_NOT_CURRENT_BROWSER_TEST'}
