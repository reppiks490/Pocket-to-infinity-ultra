"""Real sequential PNG transforms through one fixed MCP and exact readback."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_image'
CLI=[sys.executable,'-I','-B',str(HERE/'native_image.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
def png(w,h,pixels):
    im=Image.new('RGBA',(w,h));im.putdata(pixels);b=io.BytesIO();im.save(b,format='PNG');return base64.b64encode(b.getvalue()).decode()
def check(d,expected,w,h):
    raw=base64.b64decode(d['png_base64'],validate=True);assert len(raw)==d['bytes'] and hashlib.sha256(raw).hexdigest()==d['png_sha256']
    with Image.open(io.BytesIO(raw)) as im:
        assert im.mode=='RGBA' and im.size==(w,h) and list(im.get_flattened_data())==expected
        assert hashlib.sha256(im.tobytes()).hexdigest()==d['rgba_sha256']
with tempfile.TemporaryDirectory(prefix='pocket-swatch-task-') as tmp:
    bad=[b'{"png_base64":"a","png_base64":"b"}',b'{"png_base64":"a","\\u0070ng_base64":"b"}',b'{"png_base64":"\xff"}',b'{"png_base64":NaN}',b' '*240001,b'{"png_base64":"a","__proto__":{}}']
    for a in bad:
        r=subprocess.run(CLI+['call','image.png_palette_histogram'],input=a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
        assert r.returncode!=0 and not r.stdout
    with subprocess.Popen(GATE+['mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
        seq=good=refused=0;used=set()
        def ask(method,params):
            global seq
            seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def take(n,a):
            global good
            r=ask('tools/call',{'name':n,'arguments':a});assert 'result' in r,(n,r)
            good+=1;used.add(n);return json.loads(r['result']['content'][0]['text'])
        try:
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'image-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools'];full=[r for v in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in v];assert listed==full and len(listed)>=207
            red=(255,0,0,255);green=(0,255,0,255);blue=(0,0,255,255);white=(255,255,255,255);clear=(0,0,0,0)
            src=png(2,2,[red,green,blue,white])
            crop=take('image.png_crop',{'png_base64':src,'left':0,'top':0,'right':1,'bottom':2});check(crop,[red,blue],1,2)
            resized=take('image.png_resize_nearest',{'png_base64':crop['png_base64'],'width':2,'height':4});check(resized,[red]*4+[blue]*4,2,4)
            pad=take('image.png_pad',{'png_base64':resized['png_base64'],'width':4,'height':6,'left':1,'top':1,'background_rgba':list(white)})
            original=[white]*4+[white,red,red,white]*2+[white,blue,blue,white]*2+[white]*4
            check(pad,original,4,6)
            overlay=png(4,6,[(0,255,0,128)]+[clear]*23)
            comp=take('image.png_alpha_composite',{'base_png_base64':pad['png_base64'],'overlay_png_base64':overlay})
            changed=[(127,255,127,255)]+original[1:];check(comp,changed,4,6)
            hist=take('image.png_palette_histogram',{'png_base64':comp['png_base64'],'limit':8})
            assert hist['distinct_colors']==4 and hist['pixels']==24 and hist['colors']==[{'rgba':list(white),'count':15},{'rgba':list(blue),'count':4},{'rgba':list(red),'count':4},{'rgba':[127,255,127,255],'count':1}]
            sheet=take('image.png_contact_sheet',{'images':[pad['png_base64'],comp['png_base64']],'columns':2,'cell_width':4,'cell_height':6,'gap':1,'background_rgba':list(clear)})
            expected=[]
            for y in range(6):expected+=original[y*4:y*4+4]+[clear]+changed[y*4:y*4+4]
            check(sheet,expected,9,6)
            audit=take('pocket_native_png_audit',{'png_base64':sheet['png_base64']})
            assert (audit['width'],audit['height'],audit['fully_transparent'],audit['opaque'])==(9,6,6,48) and audit['rgba_sha256']==sheet['rgba_sha256']
            compare=take('pocket_native_png_compare',{'left_png_base64':pad['png_base64'],'right_png_base64':comp['png_base64']})
            assert compare['different_pixels']==1 and compare['different_channels']==2 and compare['absolute_channel_error_sum']==256
            r=ask('tools/call',{'name':'image.png_crop','arguments':{'png_base64':src,'left':0,'top':0,'right':3,'bottom':2}});assert 'error' in r;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"image.png_palette_histogram","arguments":{"png_base64":"a","png_base64":"b","limit":1}}}\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'png_readbacks':5,'contact_sheet_dimensions':[9,6],'changed_pixels':compare['different_pixels'],'audit_transparent_pixels':audit['fully_transparent'],'contact_sheet_sha256':sheet['png_sha256'],'contact_sheet_rgba_sha256':sheet['rgba_sha256'],'scope':'Original synthetic swatches to exact crop/resize/pad/composite/palette/contact sheet, then existing decoded audit and comparison.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
