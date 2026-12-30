"""Render only locally generated Pocket chart or drawing SVG. No supplied paths/markup."""
import base64,hashlib,os,pathlib,shutil,struct,subprocess,tempfile,xml.etree.ElementTree as ET
from design_artifacts import chart,drawing
SVGNS='{http://www.w3.org/2000/svg}'
ALLOWED={'svg','title','rect','text','line','polygon','polyline','circle'}
ATTRS={'width','height','viewBox','role','aria-label','fill','x','y','font-family','font-size','x1','x2','y1','y2','stroke','text-anchor','points','fill-opacity','stroke-width','stroke-linecap','stroke-linejoin','cx','cy','r'}
def render_vector(kind,a):
 if kind not in ('chart','drawing'):raise ValueError('kind')
 src=(chart if kind=='chart' else drawing)(a);raw=base64.b64decode(src['file']['base64'],validate=True)
 if not 1<=len(raw)<=100000:raise ValueError('SVG bounds')
 root=ET.fromstring(raw);w,h=int(a['width']),int(a['height'])
 if root.tag!=SVGNS+'svg' or root.get('width')!=str(w) or root.get('height')!=str(h):raise ValueError('SVG dimensions')
 for e in root.iter():
  if not e.tag.startswith(SVGNS) or e.tag[len(SVGNS):] not in ALLOWED or not set(e.attrib)<=ATTRS:raise ValueError('SVG element or attribute')
  for k,v in e.attrib.items():
   if k not in ('aria-label',) and ('url(' in v.lower() or 'javascript:' in v.lower() or 'data:' in v.lower()):raise ValueError('SVG resource')
 exe=shutil.which('inkscape')
 if not exe:raise RuntimeError('Inkscape unavailable')
 with tempfile.TemporaryDirectory(prefix='pocket-vector-') as t:
  p=pathlib.Path(t);svg=p/'vector.svg';png=p/'vector.png';svg.write_bytes(raw)
  env={'PATH':os.path.dirname(exe)+os.pathsep+os.defpath,'HOME':t,'XDG_CONFIG_HOME':t,'XDG_CACHE_HOME':t,'LANG':'C.UTF-8'}
  version=subprocess.run([exe,'--version'],capture_output=True,text=True,timeout=10,env=env,check=True).stdout.strip()
  subprocess.run([exe,str(svg),'--export-type=png','--export-filename='+str(png)],capture_output=True,timeout=15,env=env,check=True)
  if not 24<=png.stat().st_size<=700000:raise ValueError('PNG size')
  blob=png.read_bytes()
 if blob[:8]!=b'\x89PNG\r\n\x1a\n' or blob[12:16]!=b'IHDR' or struct.unpack('>II',blob[16:24])!=(w,h):raise ValueError('PNG dimensions')
 return {'engine':version,'width':w,'height':h,'svg_base64':base64.b64encode(raw).decode(),'png_base64':base64.b64encode(blob).decode(),'svg_sha256':hashlib.sha256(raw).hexdigest(),'png_sha256':hashlib.sha256(blob).hexdigest(),'scope':'LOCALLY_GENERATED_VECTOR_AND_RASTER_NO_EXTERNAL_ASSETS'}
