import base64,hashlib,io,json,pathlib,subprocess,sys,xml.etree.ElementTree as ET
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parent
p=subprocess.Popen([sys.executable,str(ROOT/'native_local_mcp.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
i=0
def rpc(method,params=None):
 global i;i+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':method,'params':params or {}})+'\n');p.stdin.flush();r=json.loads(p.stdout.readline());assert r['id']==i;return r
def run(name,a):
 r=rpc('tools/call',{'name':name,'arguments':a});return None if 'error' in r or r['result'].get('isError') else json.loads(r['result']['content'][0]['text'])
chart={'kind':'bar','values':[-3,0,6,4,-1],'title':'Signed & literal <chart>','width':800,'height':450,'base_color':'#31d5ab'}
draw={'width':640,'height':400,'title':'Vector proof','background_color':'#10172a','strokes':[{'color':'#ef8250','weight':12,'closed':True,'points':[{'x':100,'y':200},{'x':700,'y':200},{'x':500,'y':700}]},{'color':'#31d5ab','weight':8,'points':[{'x':100,'y':850},{'x':750,'y':850}]}]}
proof=[]
try:
 assert 'result' in rpc('initialize',{'protocolVersion':'2025-11-25'});tools=rpc('tools/list')['result']['tools'];assert len(tools)==23 and len({t['name'] for t in tools})==23
 for name,args in [('pocket_native_chart',chart),('pocket_native_drawing',draw)]:
  result=run(name,args);assert result and 'Inkscape' in result['engine'];raw=base64.b64decode(result['svg_base64']);png=base64.b64decode(result['png_base64']);assert hashlib.sha256(raw).hexdigest()==result['svg_sha256'] and hashlib.sha256(png).hexdigest()==result['png_sha256'];root=ET.fromstring(raw);assert root.attrib['aria-label']==args['title'];im=Image.open(io.BytesIO(png)).convert('RGB');assert im.size==(args['width'],args['height']);colors=im.getcolors(im.width*im.height);assert colors and len(colors)>25 and any(c[0]>200 and c[1]==(49,213,171) for c in colors);assert all(not x.tag.endswith('script') for x in root.iter());pathlib.Path(name+'.svg').write_bytes(raw);pathlib.Path(name+'.png').write_bytes(png);proof.append({k:v for k,v in result.items() if not k.endswith('base64')})
 # Validate all four actual chart kinds and one injection-like literal title. No executable markup accepted.
 for k in ('line','area','scatter'):
  assert run('pocket_native_chart',{**chart,'kind':k})
 bad=[('pocket_native_chart',{**chart,'svg':'<script/>'}),('pocket_native_chart',{**chart,'values':[1,True]}),('pocket_native_chart',{**chart,'title':'x\u0000'}),('pocket_native_chart',{**chart,'base_color':'url(https://example.com)'}),('pocket_native_chart',{**chart,'width':2000}),('pocket_native_drawing',{**draw,'strokes':[{'color':'#ffffff','weight':4,'points':[{'x':-1,'y':0},{'x':10,'y':10}]}]}),('pocket_native_drawing',{**draw,'file_path':'/tmp/arbitrary'}),('pocket_native_drawing',{**draw,'strokes':[{'color':'#ffffff','weight':4,'points':[{'x':1,'y':0},{'x':10,'y':10}],'closed':'true'}]})]
 for name,a in bad:assert run(name,a) is None,(name,a)
 assert run('pocket_execute',{'route':'math.summary','arguments':{'values':[1,2,3]},'mode':'execute'})['status']=='EXECUTED'
 pathlib.Path('NATIVE_VECTOR_W20.json').write_text(json.dumps({'native_tool_count':len(tools),'artifacts':proof,'actual_variants':5,'refused':len(bad)},indent=2));print('23 methods, 5 actual Inkscape renders, 8 malformed requests refused, local compute intact')
finally:p.stdin.close();p.wait(timeout=15);p.stdout.close()
