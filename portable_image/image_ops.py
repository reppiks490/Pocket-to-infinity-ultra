"""Fixed small PNG pixel transforms on caller-supplied data; no files or URLs."""
import base64,hashlib,io
from collections import Counter
from PIL import Image,__version__
from native_pixels import read_png,MAX_ENCODED
def require(ok):
    if not ok:raise ValueError('unsupported bounded PNG operation')
def fields(a,keys):require(type(a) is dict and set(a)==set(keys))
def integer(v,lo,hi):require(type(v) is int and lo<=v<=hi);return v
def dimensions(w,h):return integer(w,1,512),integer(h,1,512)
def rgba_color(v):
    require(type(v) is list and len(v)==4);return tuple(integer(x,0,255) for x in v)
def decode(s):
    w,h,_,rgba,digest=read_png(s)
    return Image.frombytes('RGBA',(w,h),rgba),digest
def artifact(im,inputs):
    w,h=dimensions(*im.size);require(im.mode=='RGBA')
    # Rebuild from only decoded pixels, discarding all metadata.
    rawpixels=im.tobytes();clean=Image.frombytes('RGBA',(w,h),rawpixels)
    out=io.BytesIO();clean.save(out,format='PNG',compress_level=9)
    raw=out.getvalue();encoded=base64.b64encode(raw).decode('ascii')
    require(len(encoded)<=MAX_ENCODED)
    # Same original bounded read contract on generated result.
    aw,ah,_,actual,digest=read_png(encoded)
    require((aw,ah)==(w,h) and actual==rawpixels)
    return {'width':w,'height':h,'mode':'RGBA','png_base64':encoded,'png_sha256':digest,'rgba_sha256':hashlib.sha256(actual).hexdigest(),'bytes':len(raw),'input_sha256':inputs,'engine':'Pillow '+__version__,'scope':'Decoded RGBA only, re-encoded without caller metadata; no color management'}
def crop(a):
    fields(a,('png_base64','left','top','right','bottom'))
    im,d=decode(a['png_base64']);w,h=im.size
    left=integer(a['left'],0,w-1);top=integer(a['top'],0,h-1);right=integer(a['right'],left+1,w);bottom=integer(a['bottom'],top+1,h)
    return artifact(im.crop((left,top,right,bottom)),[d])
def resize(a):
    fields(a,('png_base64','width','height'))
    im,d=decode(a['png_base64']);sz=dimensions(a['width'],a['height'])
    out=artifact(im.resize(sz,Image.Resampling.NEAREST),[d]);out['resampling']='nearest';return out
def pad(a):
    fields(a,('png_base64','width','height','left','top','background_rgba'))
    im,d=decode(a['png_base64']);w,h=dimensions(a['width'],a['height'])
    require(im.width<=w and im.height<=h)
    x=integer(a['left'],0,w-im.width);y=integer(a['top'],0,h-im.height)
    canvas=Image.new('RGBA',(w,h),rgba_color(a['background_rgba']))
    canvas.paste(im,(x,y))
    return artifact(canvas,[d])
def composite(a):
    fields(a,('base_png_base64','overlay_png_base64'))
    base,d1=decode(a['base_png_base64']);over,d2=decode(a['overlay_png_base64'])
    require(base.size==over.size)
    out=artifact(Image.alpha_composite(base,over),[d1,d2]);out['operation']='source_over_overlay_on_base';return out
def contact(a):
    fields(a,('images','columns','cell_width','cell_height','gap','background_rgba'))
    imgs=a['images'];require(type(imgs) is list and 2<=len(imgs)<=6)
    cols=integer(a['columns'],1,len(imgs));cw,ch=dimensions(a['cell_width'],a['cell_height']);gap=integer(a['gap'],0,32);rows=(len(imgs)+cols-1)//cols
    w,h=dimensions(cols*cw+(cols-1)*gap,rows*ch+(rows-1)*gap)
    canvas=Image.new('RGBA',(w,h),rgba_color(a['background_rgba']));locations=[];pins=[]
    for i,s in enumerate(imgs):
        im,d=decode(s);require(im.width<=cw and im.height<=ch)
        x=i%cols*(cw+gap)+(cw-im.width)//2;y=i//cols*(ch+gap)+(ch-im.height)//2
        canvas.paste(im,(x,y));locations.append({'index':i,'left':x,'top':y,'width':im.width,'height':im.height});pins.append(d)
    out=artifact(canvas,pins);out['placements']=locations;out['rows']=rows;out['columns']=cols;return out
def histogram(a):
    fields(a,('png_base64','limit'))
    im,d=decode(a['png_base64']);limit=integer(a['limit'],1,128)
    raw=im.tobytes();colors=Counter(zip(raw[0::4],raw[1::4],raw[2::4],raw[3::4]))
    order=sorted(colors.items(),key=lambda c:(-c[1],c[0]));top=order[:limit];n=im.width*im.height
    return {'width':im.width,'height':im.height,'pixels':n,'distinct_colors':len(colors),'colors':[{'rgba':list(c),'count':v} for c,v in top],'other_pixels':n-sum(v for _,v in top),'input_sha256':d,'scope':'Exact decoded RGBA counts including transparent pixels and hidden RGB, no perceptual grouping'}
OPERATIONS={'image.png_crop':crop,'image.png_resize_nearest':resize,'image.png_pad':pad,'image.png_alpha_composite':composite,'image.png_contact_sheet':contact,'image.png_palette_histogram':histogram}
