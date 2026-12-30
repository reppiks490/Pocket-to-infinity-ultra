import {arr,bool,check,choice,int,num,obj,path,point,tool} from './schema.mjs'
import {symbols} from './symbols.mjs'
import {strokes} from './glyphs.mjs'
import {letter} from './letter.mjs'

const lettering=letter.find(t=>t.id==='letter.line')
const {face,text,capHeight}=lettering.input.properties
const icon=choice(...Object.keys(symbols)),size=num(1,10000),mm=num(.1,10000)
const blank={width:mm,height:mm},measure=num(0,1e12)
const drawing=extra=>obj({outlines:arr(path,0,512),folds:arr(path,1,512),
 guide:choice('engrave'),strokeLength:measure,...extra})
const rectangle=(w,h)=>[[0,0],[w,0],[w,h],[0,h]]
const circle=([x,y],r,n=72)=>Array.from({length:n},(_,i)=>
 [x+r*Math.cos(2*Math.PI*i/n),y+r*Math.sin(2*Math.PI*i/n)])

function bounds(paths){
 let left=Infinity,right=-Infinity,bottom=Infinity,top=-Infinity
 for(const p of paths)for(const [x,y] of p){
  left=Math.min(x,left)
  right=Math.max(x,right)
  bottom=Math.min(y,bottom)
  top=Math.max(y,top)
 }
 const width=right-left,height=top-bottom
 check(Number.isFinite(width+height)&&width+height>0,'No visible strokes')
 return {paths,width,height,cx:(left+right)/2,cy:(bottom+top)/2}
}

function glyph(name,angle=0,mirror=false){
 const a=angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a)
 return bounds(strokes(symbols[name]).map(p=>{
  // A round-capped point in the original art needs a real toolpath.
  const [x0,y0]=p[0]
  if(p.every(([x,y])=>Math.hypot(x-x0,y-y0)<=.02)){
   p=circle(p[0],.32,16)
   p.push([...p[0]])
  }
  return p.map(([u,v])=>{
   const x=mirror?-u:u,y=-v
   return [c*x-s*y,s*x+c*y]
  })
 }))
}
function place(shape,x,y,f){
 return shape.paths.map(p=>p.map(([u,v])=>[x+(u-shape.cx)*f,y+(v-shape.cy)*f]))
}
const scale=(shape,limit)=>limit/Math.max(shape.width,shape.height)

function finish(outlines,folds,extra){
 check(outlines.length<=512&&folds.length<=512,'Reduce the number of strokes or stations to fit 512 paths per layer.')
 check([...outlines,...folds].reduce((n,p)=>n+p.length,0)<=16000,'Drawing exceeds 16,000 points.')
 let strokeLength=0
 for(const p of folds)for(let i=1;i<p.length;i++){
  const [x,y]=p[i-1]
  strokeLength+=Math.hypot(p[i][0]-x,p[i][1]-y)
 }
 return {outlines,folds,guide:'engrave',strokeLength,...extra}
}
function symbol({icon,size,angle,mirror}){
 const shape=glyph(icon,angle,mirror),f=scale(shape,size)
 return finish([],place(shape,0,0,f),{width:shape.width*f,height:shape.height*f})
}

function plate({icon,size,text,face,capHeight,width,height,margin,hole}){
 // Keep the entire artwork below the holes. Center the pair by ink bounds.
 const w=width-3*margin,h=height-3*margin-hole
 check(w>=2*hole&&h>0,'Leave room for both mounting holes and margins.')
 const x=margin+hole/2,y=height-x,centers=[[x,y],[width-x,y]]
 const shape=glyph(icon),g=scale(shape,size)
 const label=bounds(lettering.run({text,face,capHeight,tracking:0,align:'left'}).folds)
 const span=shape.width*g+label.width
 const f=Math.min(1,span?w/span:1,h/Math.max(shape.height*g,label.height))
 check(size*f>=1&&capHeight*f>=.1,'Artwork too small. Enlarge the plate or shorten the label.')
 const cy=margin+h/2,left=(width-span*f-margin)/2
 const symbolPaths=place(shape,left+shape.width*g*f/2,cy,g*f)
 const labelPaths=place(label,left+shape.width*g*f+margin+label.width*f/2,cy,f)
 return finish([rectangle(width,height),...centers.map(p=>circle(p,hole/2))],
  symbolPaths.concat(labelPaths),{centers,actualSize:size*f,actualCapHeight:capHeight*f,iconStrokes:symbolPaths.length})
}

const station=obj({boreCenter:point,iconCenter:point,firstStroke:int(0,511),count:int(1,512)})
function panel({icons,size,width,height,bore,rows,columns,gap}){
 check(icons.length===rows*columns,'Supply exactly one icon per station in row order.')
 // Each cell contains the bore disk and the full icon square with a gap on every side.
 const pitchX=width/columns,pitchY=height/rows,stack=bore+gap+size
 check(pitchX>=Math.max(size,bore)+2*gap&&pitchY>=stack+2*gap,
  'Bores, icons and clearances cannot fit. Increase the panel size or reduce the grid.')
 const outlines=[rectangle(width,height)],folds=[],stations=[]
 for(const [i,name] of icons.entries()){
  const x=(i%columns+.5)*pitchX
  const y=height-(Math.floor(i/columns)+.5)*pitchY-stack/2
  const boreCenter=[x,y+bore/2],iconCenter=[x,y+bore+gap+size/2]
  const shape=glyph(name),paths=place(shape,...iconCenter,scale(shape,size))
  stations.push({boreCenter,iconCenter,firstStroke:folds.length,count:paths.length})
  outlines.push(circle(boreCenter,bore/2))
  folds.push(...paths)
 }
 return finish(outlines,folds,{stations,pitchX,pitchY})
}

export const marks=[
 tool('mark.symbol','Engrave a vector symbol','Mirror left to right, then rotate counterclockwise in degrees. Size fits the longest rotated dimension in mm about the origin.',
  obj({icon,size,angle:num(-360,360),mirror:bool}),drawing({width:measure,height:measure}),
  {icon:'cpu',size:30,angle:0,mirror:false},symbol),
 tool('mark.plate','Fit a hanging sign','Place a symbol and printable ASCII inscription below two mounting holes. Hole is a diameter. Size and cap height shrink together to preserve margins in mm.',
  obj({icon,size,text,face,capHeight,...blank,margin:mm,hole:mm}),
  drawing({centers:arr(point,2,2),actualSize:size,actualCapHeight:capHeight,iconStrokes:int(1,512)}),
  {icon:'cpu',size:24,text:'Pocket Lab',face:'Simplex',capHeight:14,width:150,height:52,margin:4,hole:5},plate),
 tool('mark.panel','Label a hardware front panel','Center a symbol above each switch bore. Supply one icon per cell from the top left in row order. Bore is a diameter. Gap protects each cell edge and separates label and bore in mm.',
  obj({icons:arr(icon,1,64),size,bore:mm,gap:mm,rows:int(1,64),columns:int(1,64),...blank}),
  drawing({stations:arr(station,1,64),pitchX:measure,pitchY:measure}),
  {icons:['cpu','power','camera','mic','wifi','volume-2'],size:9,bore:6,gap:2,rows:2,columns:3,width:108,height:56},panel)
]
