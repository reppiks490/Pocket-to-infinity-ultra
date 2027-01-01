import base64,copy,json,pathlib,xml.etree.ElementTree as ET,math
from pocket_executor import Executor
e=Executor();assert len(e.routes)==901
examples=json.loads(pathlib.Path('galaxy/examples.json').read_text());cases=[]
expected=['viz.box_plot','viz.candlestick','viz.donut','viz.sankey','viz.stacked_area','viz.violin']
assert sorted(k for k in e.routes if k.startswith('viz.'))==expected
def audit_svg(r):
 b=base64.b64decode(r['file']['base64'],validate=True);assert len(b)==r['bytes'] and r['file']['mime']=='image/svg+xml'
 root=ET.fromstring(b);assert root.tag=='{http://www.w3.org/2000/svg}svg'
 tags={'svg','title','rect','line','text','g','path','polyline','polygon','circle'}
 for el in root.iter():
  assert el.tag.split('}')[-1] in tags,(el.tag,el.attrib)
  assert not any(k.lower().startswith('on') or k.split('}')[-1].lower() in ['href','src','style'] for k in el.attrib)
  assert not any('url(' in v.lower() or 'javascript:' in v.lower() for v in el.attrib.values() if v!=el.attrib.get('aria-label'))
 assert r['scope']=='SUPPLIED_DATA_STATIC_SVG_ONLY'
 return b
def ck(k,a,verify=None,status='EXECUTED'):
 q=e.run(k,a,'execute');assert q['status']==status,(k,a,q)
 if status=='EXECUTED':
  r=q['result'];b=audit_svg(r)
  if verify:verify(r['summary'])
  assert b'<script>' not in b
 else:assert not q['attempted'],q
 cases.append({'route':k,'arguments':a,'status':status,'result':q.get('result')})
def eq(x,y):assert x==y,(x,y)
ck('viz.box_plot',examples['viz.box_plot'],lambda x:eq((x['groups'][0]['median'],x['groups'][0]['outliers'],x['groups'][0]['high_whisker']),(3,[100],5)))
ck('viz.candlestick',examples['viz.candlestick'],lambda x:eq((x['first_ohlc'],x['last_ohlc'],x['minimum'],x['maximum']),([2,4,1,3],[3,5,2,4],1,5)))
ck('viz.donut',examples['viz.donut'],lambda x:eq((x['total'],[i['percentage'] for i in x['slices']]),(10,[70,30])))
ck('viz.sankey',examples['viz.sankey'],lambda x:eq((x['source_total'],x['terminal_total'],x['links']),(5,5,3)))
ck('viz.stacked_area',examples['viz.stacked_area'],lambda x:eq(x['totals'],[5,9]))
ck('viz.violin',examples['viz.violin'],lambda x:eq([(g['count'],g['median']) for g in x['groups']],[(2,2),(2,3)]))
for k in expected:
 a=copy.deepcopy(examples[k]);a['title']='Literal <script> & "quoted"';ck(k,a);assert '&lt;script&gt;' in base64.b64decode(cases[-1]['result']['file']['base64']).decode()
 ck(k,{**examples[k],'url':'https://example.com'},status='REFUSED')
 ck(k,{**examples[k],'width':10},status='REFUSED')
# Semantic invalid inputs must fail before execution.
for k,mut in [('viz.box_plot',lambda a:a['groups'][0].update(values=[])),('viz.candlestick',lambda a:a['rows'][0].update(h=1)),('viz.donut',lambda a:a['rows'][0].update(value=-1)),('viz.sankey',lambda a:a['rows'][0].update(v=6)),('viz.sankey',lambda a:a['rows'].append({'s':'Output A','t':'Input','v':3})),('viz.stacked_area',lambda a:a['rows'][0].update(A=-1)),('viz.violin',lambda a:a['rows'].pop())]:
 a=copy.deepcopy(examples[k]);mut(a);ck(k,a,status='REFUSED')
pathlib.Path('C_VIZ_W51_PY.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False))
print(len(cases),'cases, 12 actual SVG outputs independently parsed, 19 refusals')
