"""Known exact pixel outputs for six fixed small PNG methods."""
import base64,hashlib,io,json,pathlib,random,subprocess,sys,tempfile
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_image'
CLI=[sys.executable,'-I','-B',str(HERE/'native_image.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text());names={x['name'] for x in manifest}
def png(w,h,pixels,mode='RGBA'):
    im=Image.new(mode,(w,h));im.putdata(pixels);b=io.BytesIO();im.save(b,format='PNG');return base64.b64encode(b.getvalue()).decode()
def read(d,w,h,pixels):
    raw=base64.b64decode(d['png_base64'],validate=True);assert len(raw)==d['bytes'] and hashlib.sha256(raw).hexdigest()==d['png_sha256']
    with Image.open(io.BytesIO(raw)) as im:
        assert im.format=='PNG' and im.mode=='RGBA' and im.size==(w,h)
        assert list(im.get_flattened_data())==pixels
        assert hashlib.sha256(im.tobytes()).hexdigest()==d['rgba_sha256']
    assert len(d['png_base64'])<=100000
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='png-qa-') as tmp:
        p=None;seq=good=bad=0;used=set()
        if unified:p=subprocess.Popen(GATE+['mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def rpc(m,a):
            nonlocal seq
            seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':m,'params':a})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def call(n,a):
            if unified:
                r=rpc('tools/call',{'name':n,'arguments':a})
                return None if 'error' in r else json.loads(r['result']['content'][0]['text'])
            r=subprocess.run(CLI+['call',n],input=json.dumps(a),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15,cwd=tmp)
            return None if r.returncode else json.loads(r.stdout)
        def take(n,a):
            nonlocal good
            r=call(n,a);assert r is not None,(n,list(a));used.add(n);good+=1;return r
        def reject(n,a):
            nonlocal bad
            assert call(n,a) is None,(n,list(a));bad+=1
        try:
            if unified:
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'png-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            red=(255,0,0,255);green=(0,255,0,255);blue=(0,0,255,255);clear=(12,34,56,0);white=(255,255,255,255);half=(255,0,0,128)
            pix=[red,green,blue,clear];src=png(2,2,pix)
            r=take('image.png_crop',{'png_base64':src,'left':1,'top':0,'right':2,'bottom':2});read(r,1,2,[green,clear]);assert r['input_sha256']==[hashlib.sha256(base64.b64decode(src)).hexdigest()]
            r=take('image.png_crop',{'png_base64':src,'left':0,'top':0,'right':2,'bottom':2});read(r,2,2,pix)
            r=take('image.png_crop',{'png_base64':png(2,1,[(1,2,3),(4,5,6)],'RGB'),'left':1,'top':0,'right':2,'bottom':1});read(r,1,1,[(4,5,6,255)])
            r=take('image.png_resize_nearest',{'png_base64':src,'width':4,'height':4});read(r,4,4,[red,red,green,green]*2+[blue,blue,clear,clear]*2)
            r=take('image.png_resize_nearest',{'png_base64':src,'width':1,'height':1});read(r,1,1,[clear])
            r=take('image.png_resize_nearest',{'png_base64':src,'width':2,'height':2});read(r,2,2,pix)
            r=take('image.png_pad',{'png_base64':src,'width':4,'height':3,'left':1,'top':1,'background_rgba':list(white)});read(r,4,3,[white]*4+[white,red,green,white]+[white,blue,clear,white])
            r=take('image.png_pad',{'png_base64':src,'width':2,'height':2,'left':0,'top':0,'background_rgba':list(white)});read(r,2,2,pix)
            r=take('image.png_alpha_composite',{'base_png_base64':png(2,1,[blue,red]),'overlay_png_base64':png(2,1,[half,clear])});read(r,2,1,[(128,0,127,255),red])
            r=take('image.png_alpha_composite',{'base_png_base64':png(1,1,[clear]),'overlay_png_base64':png(1,1,[half])});read(r,1,1,[half])
            r=take('image.png_contact_sheet',{'images':[png(1,1,[red]),png(2,1,[blue,green]),png(1,1,[clear])],'columns':2,'cell_width':2,'cell_height':2,'gap':1,'background_rgba':list(white)})
            expect=[white]*25;expect[0]=red;expect[3]=blue;expect[4]=green;expect[15]=clear;read(r,5,5,expect)
            assert r['placements']==[{'index':0,'left':0,'top':0,'width':1,'height':1},{'index':1,'left':3,'top':0,'width':2,'height':1},{'index':2,'left':0,'top':3,'width':1,'height':1}]
            r=take('image.png_palette_histogram',{'png_base64':png(3,2,[red,blue,red,clear,green,blue]),'limit':2})
            assert r['distinct_colors']==4 and r['colors']==[{'rgba':list(blue),'count':2},{'rgba':list(red),'count':2}] and r['other_pixels']==2
            r=take('image.png_palette_histogram',{'png_base64':png(2,1,[clear,(0,0,0,0)]),'limit':128});assert r['distinct_colors']==2 and r['other_pixels']==0
            assert used==names
            for n in names:reject(n,{'extra':True})
            for n,a in [
                ('image.png_crop',{'png_base64':src,'left':0,'top':0,'right':3,'bottom':2}),('image.png_crop',{'png_base64':src,'left':1,'top':0,'right':1,'bottom':2}),('image.png_crop',{'png_base64':src,'left':True,'top':0,'right':2,'bottom':2}),
                ('image.png_resize_nearest',{'png_base64':src,'width':513,'height':2}),('image.png_resize_nearest',{'png_base64':src,'width':0,'height':2}),('image.png_resize_nearest',{'png_base64':src,'width':1.5,'height':2}),
                ('image.png_pad',{'png_base64':src,'width':1,'height':2,'left':0,'top':0,'background_rgba':list(white)}),('image.png_pad',{'png_base64':src,'width':3,'height':3,'left':2,'top':0,'background_rgba':list(white)}),('image.png_pad',{'png_base64':src,'width':3,'height':3,'left':1,'top':1,'background_rgba':[255,255,255,256]}),
                ('image.png_alpha_composite',{'base_png_base64':src,'overlay_png_base64':png(1,1,[red])}),
                ('image.png_contact_sheet',{'images':[src],'columns':1,'cell_width':2,'cell_height':2,'gap':0,'background_rgba':list(white)}),('image.png_contact_sheet',{'images':[src,src],'columns':2,'cell_width':300,'cell_height':2,'gap':0,'background_rgba':list(white)}),('image.png_contact_sheet',{'images':[src,src],'columns':2,'cell_width':1,'cell_height':2,'gap':0,'background_rgba':list(white)}),
                ('image.png_palette_histogram',{'png_base64':src,'limit':0}),('image.png_palette_histogram',{'png_base64':'not base64','limit':1}),('image.png_palette_histogram',{'png_base64':png(513,1,[red]*513),'limit':1}),('image.png_palette_histogram',{'png_base64':'A'*100004,'limit':1}),('image.png_palette_histogram',{'png_base64':base64.b64encode(base64.b64decode(src)+b'ignored').decode(),'limit':1}),
                ('unknown',{})]:reject(n,a)
            # Valid ordinary synthetic swatches, each below the input cap; the
            # combined lossless PNG exceeds the existing output/next-input cap.
            rng=random.Random(42)
            samples=[png(64,64,[tuple(rng.randrange(256) for _ in range(4)) for _ in range(4096)]) for _ in range(6)]
            assert all(len(v)<100000 for v in samples) and sum(map(len,samples))<240000
            reject('image.png_contact_sheet',{'images':samples,'columns':3,'cell_width':64,'cell_height':64,'gap':0,'background_rgba':[0,0,0,0]})
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Bounded synthetic PNG crop, nearest resize, exact canvas pad, alpha source-over, contact sheet and RGBA histogram'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
