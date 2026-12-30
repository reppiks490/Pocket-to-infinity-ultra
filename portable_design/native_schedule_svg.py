"""Generate editable fixed-scale SVG schedule from benign typed tasks."""
import html, re
def geometry(tasks,days):
 if type(days)is not int or not 1<=days<=90 or type(tasks)is not list or not 1<=len(tasks)<=30:raise ValueError("bounds")
 for t in tasks:
  if type(t)is not dict or set(t)!={"label","start","duration"} or type(t["label"])is not str or not re.fullmatch(r"[\w .,&()/-]{1,36}",t["label"]) or type(t["start"])is not int or type(t["duration"])is not int or t["start"]<1 or t["duration"]<1 or t["start"]+t["duration"]-1>days:raise ValueError("task")
 # Conservative allowance for 13px labels, including wide Latin/CJK glyphs.
 left=max(200,32+14*max(len(t['label']) for t in tasks))
 return left+600,left,68+30*len(tasks)+25

def schedule_svg(tasks,days):
 w,left,h=geometry(tasks,days);span=560;rh=30;top=68
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>Project schedule</title><rect width="{w}" height="{h}" fill="#ffffff"/>']
 s.append('<text x="20" y="28" font-size="18" fill="#172b4d">Project schedule</text>')
 for n in range(0,days,max(1,(days+11)//12)):
  x=left+n*span/days
  s.append(f'<path d="M{x:.3f} 48V{h-15}" stroke="#d7e2ee"/><text x="{x:.3f}" y="43" font-size="11" fill="#334155">{n+1}</text>')
 for i,t in enumerate(tasks):
  y=top+i*rh;x=left+(t["start"]-1)*span/days;length=t["duration"]*span/days
  s.append(f'<text id="task-label-{i}" x="20" y="{y+16}" font-size="13" fill="#172b4d">{html.escape(t["label"])}</text><rect x="{x:.3f}" y="{y}" width="{length:.3f}" height="22" rx="4" fill="#176b87"><title>{html.escape(t["label"])}: day {t["start"]} to {t["start"]+t["duration"]-1}</title></rect>')
 return "".join(s)+"</svg>"

def render_schedule(tasks,days):
 """Render only the internally generated schedule; no caller-provided markup/path."""
 import pathlib,shutil,subprocess,tempfile,hashlib,base64,os,struct
 text=schedule_svg(tasks,days);raw=text.encode('utf-8');exe=shutil.which('inkscape')
 if not exe:raise RuntimeError('Inkscape unavailable')
 width,_,height=geometry(tasks,days)
 with tempfile.TemporaryDirectory(prefix='pocket-schedule-') as tmp:
  p=pathlib.Path(tmp);src=p/'schedule.svg';out=p/'schedule.png';src.write_bytes(raw)
  env={'PATH':os.path.dirname(exe)+os.pathsep+os.defpath,'HOME':tmp,'XDG_CONFIG_HOME':tmp,'XDG_CACHE_HOME':tmp,'LANG':'C.UTF-8'}
  version=subprocess.run([exe,'--version'],capture_output=True,text=True,timeout=10,env=env,check=True).stdout.strip()
  subprocess.run([exe,str(src),'--export-type=png','--export-filename='+str(out)],capture_output=True,timeout=15,env=env,check=True)
  if not 24<=out.stat().st_size<=700000:raise ValueError('PNG bounds')
  blob=out.read_bytes()
 if blob[:8]!=b'\x89PNG\r\n\x1a\n' or blob[12:16]!=b'IHDR' or struct.unpack('>II',blob[16:24])!=(width,height):raise ValueError('PNG size mismatch')
 return {'engine':version,'mime':'image/svg+xml','svg':text,'sha256':hashlib.sha256(raw).hexdigest(),'png_base64':base64.b64encode(blob).decode('ascii'),'png_sha256':hashlib.sha256(blob).hexdigest(),'width':width,'height':height}
