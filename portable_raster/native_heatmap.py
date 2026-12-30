"""Rasterize only Pocket-generated heatmap SVG, via installed local Inkscape."""
import pathlib,shutil,subprocess,tempfile,hashlib,base64,os,struct
from w6_heatmap import heatmap
def render_heatmap(a):
 src=heatmap(a);raw=src['svg'].encode('utf-8');exe=shutil.which('inkscape')
 if not exe:raise RuntimeError('Inkscape unavailable')
 with tempfile.TemporaryDirectory(prefix='pocket-heatmap-') as t:
  p=pathlib.Path(t);svg=p/'heatmap.svg';png=p/'heatmap.png';svg.write_bytes(raw)
  env={'PATH':os.path.dirname(exe)+os.pathsep+os.defpath,'HOME':t,'XDG_CONFIG_HOME':t,'XDG_CACHE_HOME':t,'LANG':'C.UTF-8'}
  version=subprocess.run([exe,'--version'],capture_output=True,text=True,timeout=10,env=env,check=True).stdout.strip()
  subprocess.run([exe,str(svg),'--export-type=png','--export-filename='+str(png)],capture_output=True,timeout=15,env=env,check=True)
  if not 24<=png.stat().st_size<=700000:raise ValueError('PNG bounds')
  blob=png.read_bytes()
 if blob[:8]!=b'\x89PNG\r\n\x1a\n' or blob[12:16]!=b'IHDR' or struct.unpack('>II',blob[16:24])!=(src['width'],src['height']):raise ValueError('PNG size mismatch')
 return {'engine':version,'width':src['width'],'height':src['height'],'cells':src['cells'],'scale':src['scale'],'svg_base64':base64.b64encode(raw).decode(),'png_base64':base64.b64encode(blob).decode(),'svg_sha256':hashlib.sha256(raw).hexdigest(),'png_sha256':hashlib.sha256(blob).hexdigest()}
