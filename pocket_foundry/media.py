"""A closed, rippled torus mesh and its offline rotating studio viewer."""
from math import cos, sin, tau

from .domain_pages import _page


def _sculpt(lobes, depth):
    # Each meridian sits in a unique radial half-plane, outside the axis.
    # The two periodic seams share vertices. Winding follows du cross dv.
    rings, sides = 120, 16
    points, faces = [], []
    for i in range(rings):
        u = tau * i / rings
        wave = lobes * u
        for j in range(sides):
            v = tau * j / sides
            width = .27 + .04 * cos(wave)
            radius = 1 + .6 * depth * cos(wave) + width * cos(v)
            xyz = radius * cos(u), radius * sin(u), depth * sin(wave) + width * sin(v)
            points.append([round(n, 6) for n in xyz])
            a, b = i * sides, (i + 1) % rings * sides
            k = (j + 1) % sides
            faces.append([a + j, b + j, b + k, a + k])
    return points, faces


_CONTROLS = """
<style>
body{margin:0}main{margin:0 auto;padding:16px}canvas{cursor:grab;touch-action:none;background:#102430}
canvas:active{cursor:grabbing}#tools{display:flex;flex-wrap:wrap;margin-top:10px}
p{font-size:14px}output{font-size:14px}
</style>
<canvas width="960" height="680" tabindex="0" id="view"
 aria-label="3D sculpture. Drag or use arrow keys to turn."></canvas>
<div id="tools"><button id="play">Pause</button><button id="reset">Reset view</button>
<button id="still">Save PNG</button><button id="mesh">Save OBJ</button>
<button id="clip">Record 4s WebM</button></div>
<p>Drag or use the arrow keys to rotate. The OBJ contains the same surface as this preview.</p>
<output id="status" aria-live="polite"></output>
"""

_VIEWER = r"""
const canvas=byId('view'), ctx=canvas.getContext('2d'), play=byId('play'), clip=byId('clip');
const statusLine=byId('status'), colors=data.colors, turn=2*Math.PI;
let yaw=.4, pitch=.89, pointer=null, playing=!matchMedia('(prefers-reduced-motion: reduce)').matches;
let recording=false, changed=true, previous=0;
const glow=ctx.createRadialGradient(478,288,38,480,340,630);
glow.addColorStop(0,'#244253');glow.addColorStop(1,'#071420');
const shadow=ctx.createRadialGradient(0,0,0,0,0,1);
shadow.addColorStop(0,'rgba(0,0,0,.66)');shadow.addColorStop(1,'rgba(0,0,0,0)');
function draw(){
 const c=Math.cos(yaw),s=Math.sin(yaw),a=Math.cos(pitch),b=Math.sin(pitch);
 const pts=data.vertices.map(([x,y,z])=>{
  const X=c*x-s*y,Y=(s*x+c*y)*a-z*b,Z=(s*x+c*y)*b+z*a;
  const f=1120/(5.9-Z);
  return [X,Y,Z,480+X*f,338-Y*f];
 });
 ctx.fillStyle=glow;ctx.fillRect(0,0,960,680);
 ctx.save();ctx.translate(482,594);ctx.scale(300,46);
 ctx.fillStyle=shadow;ctx.fillRect(-1,-1,2,2);ctx.restore();
 const visible=[];
 for(let i=0;i<data.faces.length;i++){
  const [p,q,r,t]=data.faces[i].map(k=>pts[k]);
  const x=r[0]-p[0],y=r[1]-p[1],z=r[2]-p[2],u=t[0]-q[0],v=t[1]-q[1],w=t[2]-q[2];
  const nx=y*w-z*v,ny=z*u-x*w,nz=x*v-y*u;
  if(nz*(5.9-p[2])-nx*p[0]-ny*p[1]<=0)continue;
  const len=Math.hypot(nx,ny,nz);
  const diffuse=Math.max(0,(-.45*nx+.70*ny+.55*nz)/len);
  const spec=Math.pow(Math.max(0,(-.26*nx+.398*ny+.88*nz)/len),32);
  const fill=Math.max(0,(.68*nx-.41*ny+.60*nz)/len);
  const base=i%16===3?colors[1]:colors[0];
  const rgb=base.map((k,j)=>Math.round(k*(.24+.74*diffuse+.30*fill)+spec*97+fill*[9,16,25][j]));
  visible.push([(p[2]+q[2]+r[2]+t[2])/4,p,q,r,t,'rgb('+rgb.join(',')+')']);
 }
 visible.sort((a,b)=>a[0]-b[0]);
 ctx.lineWidth=.85;ctx.lineJoin='round';
 for(const [,p,q,r,t,color] of visible){
  ctx.beginPath();ctx.moveTo(p[3],p[4]);ctx.lineTo(q[3],q[4]);ctx.lineTo(r[3],r[4]);
  ctx.lineTo(t[3],t[4]);ctx.closePath();ctx.fillStyle=ctx.strokeStyle=color;ctx.fill();ctx.stroke();
 }
}
function controls(){
 play.textContent=playing?'Pause':'Play';
 play.disabled=byId('reset').disabled=clip.disabled=recording;
}
function frame(now){
 if(playing||recording){
  yaw=(yaw+Math.min(now-previous,100)*(recording?turn/4000:.00048))%turn;
  changed=true;
 }
 if(changed){draw();changed=false}
 previous=now;requestAnimationFrame(frame);
}
function rotate(dx,dy){
 if(recording)return;
 playing=false;controls();yaw+=dx;pitch+=dy;changed=true;
}
canvas.onpointerdown=e=>{
 if(recording)return;
 canvas.setPointerCapture(e.pointerId);pointer=[e.clientX,e.clientY];
};
canvas.onpointermove=e=>{
 if(!pointer||!canvas.hasPointerCapture(e.pointerId))return;
 rotate((e.clientX-pointer[0])*.012,(e.clientY-pointer[1])*.012);pointer=[e.clientX,e.clientY];
};
canvas.onlostpointercapture=()=>{pointer=null};
canvas.onkeydown=e=>{
 const delta={ArrowLeft:[-.12,0],ArrowRight:[.12,0],ArrowDown:[0,.12],ArrowUp:[0,-.12]}[e.key];
 if(delta){e.preventDefault();rotate(...delta)}
};
play.onclick=()=>{playing=!playing;controls()};
byId('reset').onclick=()=>{yaw=.4;pitch=.89;changed=true};
function save(blob,name){
 if(!blob||!blob.size){statusLine.textContent='No output received from this browser.';return}
 const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download=name;
 link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
 statusLine.textContent=name+' prepared for download.';
}
byId('still').onclick=()=>canvas.toBlob(b=>save(b,'orbit.png'),'image/png');
byId('mesh').onclick=()=>{
 const lines=data.vertices.map(v=>'v '+v.join(' ')).concat(data.faces.map(f=>'f '+f.map(n=>n+1).join(' ')));
 save(new Blob([lines.join('\n')+'\n'],{type:'text/plain'}),'orbit.obj');
};
clip.onclick=()=>{
 let stream,recorder,timer,failed=false;
 function finish(){
  clearTimeout(timer);recording=false;controls();
  if(stream)stream.getTracks().forEach(t=>t.stop());
 }
 function unavailable(){
  failed=true;finish();statusLine.textContent='WebM recording is unavailable here. PNG and OBJ exports still work.';
 }
 try{
  if(!canvas.captureStream||typeof MediaRecorder==='undefined')return unavailable();
  const mimeType=['video/webm;codecs=vp8','video/webm'].find(m=>MediaRecorder.isTypeSupported(m));
  if(!mimeType)return unavailable();
  const chunks=[];stream=canvas.captureStream(24);
  recorder=new MediaRecorder(stream,{mimeType});
  recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
  recorder.onerror=unavailable;
  recorder.onstop=()=>{finish();if(!failed)save(new Blob(chunks,{type:mimeType}),'orbit.webm')};
  recorder.start();recording=true;controls();
  statusLine.textContent='Recording a silent clip. Keep this tab visible.';
  timer=setTimeout(()=>{if(recorder.state==='recording')recorder.stop()},4000);
 }catch{unavailable()}
};
controls();requestAnimationFrame(frame);
"""


_PALETTES = {"lagoon": [[71, 199, 183], [253, 186, 92]],
             "iris": [[156, 142, 236], [157, 238, 226]],
             "copper": [[230, 129, 72], [247, 212, 133]]}


def orbit(args):
    if type(args) is not dict or set(args) - {"title", "lobes", "depth", "palette"}:
        raise ValueError("Use title, lobes, depth and palette.")
    title = args.get("title", "Tidal loop")
    lobes, depth, palette = args.get("lobes", 5), args.get("depth", .32), args.get("palette", "lagoon")
    if type(title) is not str or not 1 <= len(title.strip()) <= 100 or len(title) > 100 or "\0" in title:
        raise ValueError("Use a title of 1 to 100 characters.")
    title.encode("utf8")
    if type(lobes) is not int or not 2 <= lobes <= 9:
        raise ValueError("Use a whole number of lobes from 2 to 9.")
    if type(depth) not in (int, float) or not .05 <= depth <= .45:
        raise ValueError("Choose depth between 0.05 and 0.45.")
    if type(palette) is not str or palette not in _PALETTES:
        raise ValueError("Choose lagoon, iris or copper.")
    vertices, faces = _sculpt(lobes, depth)
    # Use one numerical spelling for OBJ coordinates in Python and the browser.
    vertices = [[int(x) if x.is_integer() else x for x in point] for point in vertices]
    lines = ["v " + " ".join(map(str, point)) for point in vertices]
    lines.extend("f " + " ".join(str(i + 1) for i in face) for face in faces)
    model = {"name": "orbit.obj", "mime": "text/plain", "text": "\n".join(lines) + "\n"}
    payload = {"vertices": vertices, "faces": faces, "colors": _PALETTES[palette]}
    return {"vertices": len(vertices), "faces": len(faces), "attachments": [model],
            "artifact": _page("orbit", title, "ORBIT STUDIO", _CONTROLS, payload, _VIEWER)}


TOOLS = {
    "studio.orbit": ("Sculpt a rippled 3D ring. Rotate it, export a mesh or PNG, and record silent WebM in supported browsers.",
                     {"title": "Tidal loop", "lobes": 5, "depth": .32, "palette": "lagoon"}, orbit),
}
