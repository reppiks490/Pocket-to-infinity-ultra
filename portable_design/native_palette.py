"""Original bounded palette card with optional native Inkscape raster render.
No caller paths, markup, remote assets, external commands or arbitrary executable input."""
import html,re,subprocess,tempfile,pathlib,hashlib,base64,os,shutil
def palette(a):
 if type(a) is not dict or set(a)!={'title','colors'}:raise ValueError('fields')
 title=a['title'];colors=a['colors']
 if type(title) is not str or not 1<=len(title)<=60 or not all(32<=ord(x)<=126 for x in title):raise ValueError('title')
 if type(colors) is not list or not 2<=len(colors)<=6 or not all(type(c)is str and re.fullmatch('#[0-9a-fA-F]{6}',c) for c in colors):raise ValueError('colors')
 colors=[c.lower() for c in colors]; w=720;h=280;cw=660//len(colors)
 def foreground(c):
  s=[int(c[i:i+2],16)/255 for i in (1,3,5)]
  l=sum((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4)*k for v,k in zip(s,(.2126,.7152,.0722)))
  return '#000000' if (l+.05)/.05>=1.05/(l+.05) else '#ffffff'
 title=html.escape(title,quote=True)
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><title>{title}</title><rect width="{w}" height="{h}" fill="#101728"/><text x="30" y="42" fill="#ffffff" font-size="24" font-family="Sans">{title}</text>'
 for i,c in enumerate(colors):
  x=30+i*cw;fg=foreground(c)
  svg+=f'<rect x="{x}" y="72" width="{cw-6}" height="160" rx="12" fill="{c}"/><text x="{x+10}" y="207" fill="{fg}" font-size="15" font-family="Sans">{c.upper()}</text>'
 return (svg+'</svg>').encode(),colors
def render(a):
 raw,colors=palette(a);exe=shutil.which('inkscape')
 if not exe:raise RuntimeError('native Inkscape unavailable')
 with tempfile.TemporaryDirectory(prefix='pocket-palette-') as t:
  p=pathlib.Path(t);src=p/'palette.svg';out=p/'palette.png';src.write_bytes(raw)
  env={'PATH':os.environ.get('PATH','/usr/bin:/bin'),'HOME':t,'XDG_CONFIG_HOME':t,'XDG_CACHE_HOME':t,'LANG':'C.UTF-8'}
  v=subprocess.run([exe,'--version'],capture_output=True,text=True,timeout=10,env=env,check=True).stdout.strip()
  subprocess.run([exe,str(src),'--export-type=png','--export-filename='+str(out)],capture_output=True,timeout=15,env=env,check=True)
  if out.stat().st_size>2000000:raise ValueError('oversize')
  png=out.read_bytes()
 return {'engine':v,'svg':base64.b64encode(raw).decode(),'png':base64.b64encode(png).decode(),'svg_sha256':hashlib.sha256(raw).hexdigest(),'png_sha256':hashlib.sha256(png).hexdigest(),'colors':colors}
