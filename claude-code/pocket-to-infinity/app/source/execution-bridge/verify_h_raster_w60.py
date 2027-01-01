import json,pathlib,copy,random,io,math
from pocket_executor import Executor
from raster_pack import SPECS
from PIL import Image
import numpy as np
from scipy import ndimage
root=pathlib.Path('.');e=Executor();assert len(e.routes)==989
fixtures=json.loads((root/'execution-bridge/raster-cases.json').read_text());results=[];rng=random.Random(73142)
def check(route,a,expected=None,refused=False):
 before=copy.deepcopy(a);r=e.run(route,a,'execute');assert a==before
 assert r['status']==('REFUSED' if refused else 'EXECUTED'),(route,r['status'],r.get('detail'))
 if expected is not None:assert r['result']==expected,(route,r['result'],expected)
 results.append({'route':route,'arguments':a,'status':r['status'],'attempted':r['attempted'],'result':r.get('result')})
 return r.get('result')
for c in fixtures:
 route=c['route'];check(route,c['args'],c['expected']);check(route,c['invalid'],refused=True)
 check(route,{},refused=True)
 for _ in range(6):
  args=copy.deepcopy(c['args'])
  for k in ('image','other','mask','template'):
   if k in args:
    limit=SPECS[route][1][k]['items']['items']['maximum']
    args[k]=[[rng.randint(0,limit) for _ in row] for row in args[k]]
  if 'rgb'in args:args['rgb']=[[[rng.randrange(256) for _ in range(3)] for _ in row] for row in args['rgb']]
  if 'indices'in args:args['indices']=[[rng.randrange(len(args['colors'])) for _ in row] for row in args['indices']]
  r=e.run(route,args,'execute');assert r['status'] in ('EXECUTED','REFUSED'),(route,r)
  results.append({'route':route,'arguments':args,'status':r['status'],'attempted':r['attempted'],'result':r.get('result')})
# Independent library or explicit mathematical oracles, including full dimensions.
im=[[rng.randrange(256) for x in range(48)] for y in range(48)];mask=[[int((x-17)**2+(y-20)**2<100 or (x-35)**2+(y-35)**2<16) for x in range(48)] for y in range(48)]
pil=Image.fromarray(np.array(im,dtype=np.uint8))
check('raster.crop',{'image':im,'x':4,'y':3,'width':17,'height':21},{'image':np.array(pil.crop((4,3,21,24))).tolist()})
check('raster.orient',{'image':im,'exif':6},{'image':np.array(pil.transpose(Image.Transpose.ROTATE_270)).tolist()})
check('raster.median',{'image':im},{'image':ndimage.median_filter(np.array(im),size=3,mode='nearest').tolist()})
check('raster.cityblock_distance',{'image':mask},{'distances':ndimage.distance_transform_cdt(1-np.array(mask),metric='taxicab').tolist()})
labs,n=ndimage.label(np.array(mask));check('raster.components',{'image':mask},{'labels':labs.tolist(),'areas':np.bincount(labs.ravel())[1:].tolist()})
check('raster.fill_holes',{'image':mask},{'image':ndimage.binary_fill_holes(np.array(mask)).astype(int).tolist()})
structure=ndimage.iterate_structure(ndimage.generate_binary_structure(2,1),2)
check('raster.binary_morphology',{'image':mask,'radius':2,'dilate':1},{'image':ndimage.binary_dilation(np.array(mask),structure=structure).astype(int).tolist()})
pgm=check('raster.pgm_write',{'image':im})['pgm'];assert list(Image.open(io.BytesIO(pgm.encode())).getdata())==sum(im,[])
check('raster.pgm_read',{'pgm':pgm},{'image':im})
runs=check('raster.run_encode',{'image':im});check('raster.run_decode',runs,{'image':im})
p=check('raster.bit_planes',{'image':im})['planes_lsb_first'];assert [[sum(p[k][y][x]<<k for k in range(8)) for x in range(48)] for y in range(48)]==im
check('raster.pgm_read',{'pgm':'P2 # nonascii é\n1 1 1 1'},refused=True)
svg=check('raster.mask_svg',{'image':mask})['svg'];(root/'H_RASTER_W60_MASK.svg').write_text(svg)
(root/'H_RASTER_W60_MASK.json').write_text(json.dumps(mask))
(root/'H_RASTER_W60_PY.json').write_text(json.dumps(results,separators=(',',':')))
print(len(results),'real Python calls',sum(x['status']=='EXECUTED' for x in results),'positive',sum(x['status']=='REFUSED' for x in results),'refused; independent Pillow/SciPy checks')
