import pathlib,base64,json,subprocess,tempfile,hashlib,io,math,collections
from PIL import Image,ImageDraw
root=pathlib.Path(__file__).resolve().parent.parent
cases=json.loads((root/'C_VIZ_W51_PY.json').read_text())
picked={};out=[]
for c in cases:
 if c['status']=='EXECUTED' and c['route'] not in picked:picked[c['route']]=c['result']
with tempfile.TemporaryDirectory(prefix='Pocket chart review ') as t:
 path=pathlib.Path(t);sheet=Image.new('RGB',(960,750),'#e4ebf7');draw=ImageDraw.Draw(sheet)
 for j,(route,r) in enumerate(sorted(picked.items())):
  f=path/(route+'.svg');p=path/(route+'.png');f.write_bytes(base64.b64decode(r['file']['base64'],validate=True))
  subprocess.run(['/usr/bin/inkscape',str(f),'--export-type=png','--export-filename='+str(p),'--export-width=460'],timeout=20,check=True,capture_output=True)
  im=Image.open(p).convert('RGB');assert im.width==460 and im.height>250
  counts=im.getcolors(maxcolors=im.width*im.height);assert counts and len(counts)>20
  if route=='viz.donut':
   scale=im.width/960;cx=960*.26*scale;cy=(600+60)/2*scale;radius=min(960*.155,(600-110)*.36)*scale
   colors=[(76,201,240),(247,37,133)];sample=collections.Counter()
   for deg in range(360):
    theta=math.radians(deg-90);rgb=im.getpixel((round(cx+radius*math.cos(theta)),round(cy+radius*math.sin(theta))))
    distances=[sum((x-y)**2 for x,y in zip(rgb,c)) for c in colors]
    if min(distances)<1200:sample[distances.index(min(distances))]+=1
   assert sum(sample.values())>=350 and abs(sample[0]/sum(sample.values())-.7)<.03,(sample,im.size)
   (root/'C_VIZ_W51_DONUT_PIXEL.json').write_text(json.dumps({'sampled_ring_pixels':dict(sample),'expected_shares':[.7,.3],'scope':'actual Inkscape raster ring midline samples excluding legend'},indent=2))
  im.thumbnail((460,218));x=8+(j%2)*480;y=14+(j//2)*250;sheet.paste(im,(x,y));draw.text((x,y+222),route,fill='#10172a')
  out.append({'route':route,'width':460,'source_sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'render_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'distinct_rgb_colors':len(counts)})
 sheet.save(root/'C_VIZ_W51_CONTACT.png')
(root/'C_VIZ_W51_RENDER.json').write_text(json.dumps({'tool':'local installed Inkscape','actual':out,'scope':'six static SVG render inspections, no external resources'},indent=2))
print('six actual local SVG raster previews')
