"""Bounded PNG pixel audit using installed Pillow; no metadata contents, paths, or URLs."""
import base64,hashlib,io,struct,warnings
from PIL import Image, __version__
MAX_ENCODED=100000
def read_png(encoded):
 if not isinstance(encoded,str) or not 1<=len(encoded)<=MAX_ENCODED:raise ValueError('PNG length')
 raw=base64.b64decode(encoded,validate=True)
 if len(raw)<33 or raw[:8]!=b'\x89PNG\r\n\x1a\n' or raw[8:16]!=b'\x00\x00\x00\rIHDR':raise ValueError('PNG signature')
 # Reject compressed metadata and animation before any native decode; strict bounded chunk framing.
 off=8;chunks=0;done=False
 while off+12<=len(raw):
  n=int.from_bytes(raw[off:off+4],'big');kind=raw[off+4:off+8];end=off+12+n;chunks+=1
  if chunks>256 or end>len(raw) or kind in (b'acTL',b'fcTL',b'fdAT',b'iCCP',b'zTXt',b'iTXt'):raise ValueError('unsupported PNG chunk')
  if kind==b'IEND':
   if n or end!=len(raw):raise ValueError('PNG trailing data')
   done=True;break
  off=end
 if not done:raise ValueError('PNG missing end')
 w,h=struct.unpack('>II',raw[16:24])
 if not 1<=w<=512 or not 1<=h<=512 or raw[24]!=8:raise ValueError('PNG bounds or bit depth')
 with warnings.catch_warnings():
  warnings.simplefilter('error')
  with Image.open(io.BytesIO(raw),formats=['PNG']) as im:
   if im.size!=(w,h) or im.format!='PNG' or getattr(im,'n_frames',1)!=1 or im.mode not in ('L','LA','P','RGB','RGBA'):raise ValueError('PNG layout')
   im.verify()
  with Image.open(io.BytesIO(raw),formats=['PNG']) as im:
   im.load();mode=im.mode;rgba=im.convert('RGBA').tobytes()
 if len(rgba)!=4*w*h:raise ValueError('pixel layout')
 return w,h,mode,rgba,hashlib.sha256(raw).hexdigest()
def audit(a):
 if not isinstance(a,dict) or set(a)!={'png_base64'}:raise ValueError('fields')
 w,h,mode,rgba,digest=read_png(a['png_base64']);n=w*h;alpha=rgba[3::4];hist=[0]*256
 for x in alpha:hist[x]+=1
 return {'engine':'Pillow '+__version__,'width':w,'height':h,'decoded_mode':mode,'pixels':n,'fully_transparent':hist[0],'partially_transparent':n-hist[0]-hist[255],'opaque':hist[255],'channel_min':[min(rgba[i::4]) for i in range(4)],'channel_max':[max(rgba[i::4]) for i in range(4)],'rgba_sha256':hashlib.sha256(rgba).hexdigest(),'file_sha256':digest,'scope':'DECODED_RGBA_NO_METADATA_CONTENT_OR_COLOR_MANAGEMENT'}
def compare(a):
 if not isinstance(a,dict) or set(a)!={'left_png_base64','right_png_base64'}:raise ValueError('fields')
 w,h,_,left,lh=read_png(a['left_png_base64']);x,y,_,right,rh=read_png(a['right_png_base64'])
 if (w,h)!=(x,y):raise ValueError('images must have equal dimensions')
 different=0;absolute=0;maximum=0;channel_count=0
 for i in range(0,len(left),4):
  d=[abs(left[i+j]-right[i+j]) for j in range(4)];different+=any(d);absolute+=sum(d);maximum=max(maximum,*d);channel_count+=sum(v!=0 for v in d)
 return {'engine':'Pillow '+__version__,'width':w,'height':h,'pixels':w*h,'different_pixels':different,'different_channels':channel_count,'absolute_channel_error_sum':absolute,'mean_channel_error':absolute/(4*w*h),'max_channel_error':maximum,'pixel_identical':different==0,'file_identical':lh==rh,'scope':'EXACT_DECODED_RGBA_INCLUDING_HIDDEN_RGB_NOT_PERCEPTUAL_SIMILARITY'}
