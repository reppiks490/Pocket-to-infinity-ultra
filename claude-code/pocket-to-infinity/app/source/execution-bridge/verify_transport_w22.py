"""Fresh local connection schema and result agreement across four new native tools."""
import base64,hashlib,io,json,pathlib,subprocess,sys
from jsonschema import Draft202012Validator
from PIL import Image
root=pathlib.Path(__file__).resolve().parent
p=subprocess.Popen([sys.executable,str(root/'native_local_mcp.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);i=0
def rpc(m,a=None):
 global i;i+=1;ident='fresh-'+str(i);p.stdin.write(json.dumps({'jsonrpc':'2.0','id':ident,'method':m,'params':a or {}})+'\n');p.stdin.flush();r=json.loads(p.stdout.readline());assert r['id']==ident;return r
def call(n,a):return rpc('tools/call',{'name':n,'arguments':a})
def enc(im):
 b=io.BytesIO();im.save(b,format='PNG');return base64.b64encode(b.getvalue()).decode()
try:
 init=rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'fresh-interop-verifier','version':'1.0'}})['result'];assert init['protocolVersion']=='2025-11-25' and init['capabilities']=={'tools':{'listChanged':False}};p.stdin.write(json.dumps({'jsonrpc':'2.0','method':'notifications/initialized'})+'\n');p.stdin.flush();tools=rpc('tools/list')['result']['tools'];assert len(tools)==19 and len({t['name'] for t in tools})==19
 schemas={t['name']:t['inputSchema'] for t in tools};hashes={}
 for n,s in schemas.items():Draft202012Validator.check_schema(s);hashes[n]=hashlib.sha256(json.dumps(s,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 a=enc(Image.new('RGBA',(4,3),(10,20,30,255)));args={'pocket_native_chart':{'kind':'line','values':[1,5,3],'title':'Fresh chart','width':640,'height':360,'base_color':'#31d5ab'},'pocket_native_drawing':{'width':400,'height':320,'title':'Fresh drawing','background_color':'#10172a','strokes':[{'points':[{'x':100,'y':100},{'x':700,'y':800}],'color':'#ffffff','weight':3}]},'pocket_native_png_audit':{'png_base64':a},'pocket_native_png_compare':{'left_png_base64':a,'right_png_base64':a}}
 good={};bad=0
 for n,x in args.items():
  v=Draft202012Validator(schemas[n]);assert v.is_valid(x);r=call(n,x);assert 'result' in r and not r['result'].get('isError');out=json.loads(r['result']['content'][0]['text']);assert 'engine' in out;good[n]={'schema_sha256':hashes[n],'engine':out['engine'],'size':[out['width'],out['height']]};
  for z in [{},{**x,'unexpected':'literal'}]:assert not v.is_valid(z);assert 'error' in call(n,z);bad+=1
 assert rpc('ping')['result']=={};assert schemas=={t['name']:t['inputSchema'] for t in rpc('tools/list')['result']['tools']};assert rpc('initialize',{'protocolVersion':'2025-11-25'})['result']['serverInfo']==init['serverInfo']
 pathlib.Path('TRANSPORT_W22.json').write_text(json.dumps({'schemas':hashes,'verified_native_calls':good,'schema_negative_matches':bad,'handshake':init,'stable_repeat_list':True,'ping':True},indent=2));print('19 valid schemas, four fresh native calls, eight matching schema refusals, stable discovery and ping')
finally:p.stdin.close();p.wait(timeout=15);p.stdout.close()
