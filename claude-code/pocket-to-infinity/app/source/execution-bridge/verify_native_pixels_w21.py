import base64,io,json,pathlib,struct,subprocess,sys,zlib
from PIL import Image,PngImagePlugin
root=pathlib.Path(__file__).resolve().parent
p=subprocess.Popen([sys.executable,str(root/'native_local_mcp.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);i=0
def rpc(m,params=None):
 global i;i+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':m,'params':params or {}})+'\n');p.stdin.flush();r=json.loads(p.stdout.readline());assert r['id']==i;return r
def run(name,a):
 r=rpc('tools/call',{'name':name,'arguments':a});return None if 'error' in r or r['result'].get('isError') else json.loads(r['result']['content'][0]['text'])
def encode(im,**opts):
 b=io.BytesIO();im.save(b,format='PNG',**opts);return base64.b64encode(b.getvalue()).decode()
A='pocket_native_png_audit';C='pocket_native_png_compare';im=Image.new('RGBA',(2,2));im.putdata([(0,10,20,0),(255,50,100,128),(32,64,96,255),(20,30,40,255)]);a=encode(im);meta=PngImagePlugin.PngInfo();meta.add_text('literal','synthetic metadata not returned');same=encode(im,pnginfo=meta);other=im.copy();other.putpixel((0,0),(1,10,20,0));b=encode(other);different_shape=encode(Image.new('RGB',(3,2)))
try:
 assert 'result' in rpc('initialize',{'protocolVersion':'2025-11-25'});tools=rpc('tools/list')['result']['tools'];assert len(tools)==19
 r=run(A,{'png_base64':a});assert r['fully_transparent']==1 and r['partially_transparent']==1 and r['opaque']==2 and r['channel_max']==[255,64,100,255] and r['channel_min']==[0,10,20,0]
 assert run(A,{'png_base64':same})['rgba_sha256']==r['rgba_sha256'];assert 'synthetic' not in json.dumps(run(A,{'png_base64':same}));q=run(C,{'left_png_base64':a,'right_png_base64':same});assert q['pixel_identical'] and not q['file_identical'];d=run(C,{'left_png_base64':a,'right_png_base64':b});assert d['different_pixels']==1 and d['different_channels']==1 and d['absolute_channel_error_sum']==1 and d['mean_channel_error']==1/16 and d['max_channel_error']==1
 palette=Image.new('P',(2,1));palette.putpalette([255,0,0,0,255,0]+[0]*762);palette.putdata([0,1]);q2=run(A,{'png_base64':encode(palette,transparency=0)});assert q2['fully_transparent']==1 and q2['opaque']==1
 animated=encode(im,save_all=True,append_images=[other],duration=100,loop=0);oversize=encode(Image.new('RGB',(513,1)));truncated=base64.b64encode(base64.b64decode(a)[:40]).decode();compressed=PngImagePlugin.PngInfo();compressed.add_text('data','fixture',zip=True);trailing=base64.b64encode(base64.b64decode(a)+b'extra').decode();bad=[(A,{'png_base64':encode(im,pnginfo=compressed)}),(A,{'png_base64':trailing}),(A,{'png_base64':animated}),(A,{'png_base64':oversize}),(A,{'png_base64':truncated}),(A,{'png_base64':'https://example.com'}),(A,{'png_base64':a,'path':'/tmp/x'}),(A,{'png_base64':'A'*100004}),(C,{'left_png_base64':a,'right_png_base64':different_shape}),(C,{'left_png_base64':a,'right_png_base64':'bad!'})]
 for name,args in bad:assert run(name,args) is None,(name,args)
 assert run('pocket_execute',{'route':'math.summary','arguments':{'values':[1,2,3]},'mode':'execute'})['status']=='EXECUTED'
 pathlib.Path('NATIVE_PIXELS_W21.json').write_text(json.dumps({'native_tool_count':len(tools),'audit':r,'compare_metadata_only':q,'compare_one_channel':d,'palette':q2,'refused':len(bad)},indent=2));print('19 methods, exact PNG transparency and pixel comparisons, 10 refusals, math intact')
finally:p.stdin.close();p.wait(timeout=15);p.stdout.close()
