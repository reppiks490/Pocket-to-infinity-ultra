import {num,int,str,arr,obj,choice,path,mesh,check,tool} from './schema.mjs'
import {archive,base64,binary,file,utf8} from './files.mjs'

const decimal=/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/
function readNumber(s){
 check(s&&s.length<64&&decimal.test(s)&&Number.isFinite(+s)&&(+s!==0||!/[1-9]/.test(s.split(/[Ee]/)[0])),'Invalid numeric coordinate')
 return Number(s)
}
const example={vertices:[[0,0,0],[20,0,0],[0,20,0],[0,0,20]],faces:[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]}
function readObj({text}){
 const vertices=[],faces=[]
 for(const line of text.split(/\r?\n/)){
  const [tag,...fields]=line.split('#')[0].trim().split(/\s+/)
  if(!tag)continue
  if(tag==='v'&&fields.length===3)vertices.push(fields.map(readNumber))
  else if(tag==='f'&&fields.length===3){
   faces.push(fields.map(s=>{
    check(/^-?[1-9]\d{0,5}$/.test(s),'Use plain triangular faces with vertex indices only')
    const i=+s<0?vertices.length+(+s):+s-1
    check(i>=0&&i<vertices.length,'OBJ vertex is missing')
    return i
   }))
  }else check(false,'Use only vertices, triangular faces and comments in OBJ')
  check(vertices.length<=12000&&faces.length<=24000,'Reduce mesh resolution')
 }
 return {vertices,faces}
}
function readStl({base64}){
 const data=binary(base64),view=new DataView(data.buffer)
 check(data.length>=84,'STL header missing')
 const n=view.getUint32(80,true)
 check(n>=1&&n<=24000&&data.length===84+50*n,'Check STL length or facet count')
 const vertices=[],faces=[],lookup=new Map()
 for(let p=84;p<data.length;p+=50){
  check(view.getUint16(p+48,true)===0,'STL attributes are unsupported')
  for(let i=0;i<3;i++)check(Number.isFinite(view.getFloat32(p+4*i,true)),'Invalid normal')
  faces.push([0,1,2].map(i=>{
   const a=[0,1,2].map(j=>view.getFloat32(p+12+12*i+j*4,true))
   const key=a.join(',')
   if(!lookup.has(key)){lookup.set(key,vertices.length);vertices.push(a)}
   return lookup.get(key)
  }))
  check(vertices.length<=12000,'Too many unique vertices')
 }
 return {vertices,faces}
}
function normal([a,b,c]){
 const [x,y,z]=b.map((v,i)=>v-a[i]),[u,v,w]=c.map((n,i)=>n-a[i])
 const d=[y*w-z*v,z*u-x*w,x*v-y*u],length=Math.hypot(...d)
 check(length>0,'Zero area triangle at export precision')
 return d.map(t=>t/length)
}
function stl({mesh:{vertices,faces}}){
 const bytes=new Uint8Array(84+50*faces.length),view=new DataView(bytes.buffer)
 bytes.set(utf8('Pocket Maker | dimensions in mm'))
 view.setUint32(80,faces.length,true)
 faces.forEach((f,i)=>{
  const pts=f.map(j=>vertices[j].map(Math.fround))
  ;[...normal(pts),...pts.flat()].forEach((v,j)=>view.setFloat32(84+50*i+4*j,v,true))
 })
 return file('part.stl',bytes)
}
function printModel({mesh:{vertices,faces}}){
 const vs=vertices.map(([x,y,z])=>'<vertex x="'+x+'" y="'+y+'" z="'+z+'"/>')
 const fs=faces.map(([a,b,c])=>{
  normal([vertices[a],vertices[b],vertices[c]])
  return '<triangle v1="'+a+'" v2="'+b+'" v3="'+c+'"/>'
 })
 return file('part.3mf',archive({
  '[Content_Types].xml':'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>',
  '_rels/.rels':'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
  '3D/3dmodel.model':'<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources><object id="1" type="model"><mesh><vertices>'+vs.join('')+'</vertices><triangles>'+fs.join('')+'</triangles></mesh></object></resources><build><item objectid="1"/></build></model>'
 }))
}
const drawing=obj({outlines:arr(path,0,512),folds:arr(path,0,512),guide:choice('fold','engrave')},['guide'])
const demo={outlines:[[[0,0],[60,0],[60,40],[0,40]]],folds:[[[30,0],[30,40]]]}
function lines({outlines,folds}){
 const all=[...outlines,...folds]
 check(all.length&&all.reduce((n,p)=>n+p.length,0)<=16000,'Use 1–16000 drawing points')
 for(const p of outlines)check(p.length>=3,'Closed paths require at least three points')
 return all.map((p,i)=>[p,i<outlines.length])
}
function dxf(input){
 const text=['0','SECTION','2','ENTITIES']
 for(const [p,cut] of lines(input)){
  const layer=cut?'CUT':input.guide==='engrave'?'ENGRAVE':'FOLD'
  text.push('0','POLYLINE','8',layer,'66','1','70',cut?'1':'0','10','0','20','0','30','0')
  for(const [x,y] of p)text.push('0','VERTEX','8',layer,'10',x,'20',y,'30','0')
  text.push('0','SEQEND','8',layer)
 }
 return file('template.dxf',[...text,'0','ENDSEC','0','EOF',''].join('\r\n'))
}
function readDxf({text}){
 const a=text.trim().split(/\r?\n/).map(x=>x.trim())
 let i=0
 const get=(code,value)=>{
  check(a[i++]===code&&i<a.length&&(value===undefined||a[i]===value),'Expected a Pocket POLYLINE DXF file')
  return a[i++]
 }
 get('0','SECTION');get('2','ENTITIES')
 const outlines=[],folds=[]
 let guide
 while(a[i+1]==='POLYLINE'){
  get('0');const layer=get('8')
  check(['CUT','FOLD','ENGRAVE'].includes(layer),'Use CUT, ENGRAVE or FOLD layers')
  if(layer!=='CUT'){check(!guide||guide===layer,'Use one guide type');guide=layer}
  get('66','1');get('70',layer==='CUT'?'1':'0')
  for(const key of ['10','20','30'])get(key,'0')
  const p=[]
  while(a[i+1]==='VERTEX'){
   get('0');get('8',layer);p.push([readNumber(get('10')),readNumber(get('20'))]);get('30','0')
  }
  get('0','SEQEND');get('8',layer)
  ;(layer==='CUT'?outlines:folds).push(p)
 }
 get('0','ENDSEC');get('0','EOF');check(i===a.length,'Trailing DXF data')
 lines({outlines,folds})
 return guide==='ENGRAVE'?{outlines,folds,guide:'engrave'}:{outlines,folds}
}
function bounds(paths){
 let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity
 for(const [p] of paths)for(const [x,y] of p){x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y)}
 return {x0,y0,x1,y1,w:x1-x0,h:y1-y0}
}
const fmt=v=>String(+v.toFixed(6))
function svg(input){
 const paths=lines(input),{x0,y1,w,h}=bounds(paths)
 const d=paths.map(([p,cut])=>'<path '+(cut?'stroke="#133a53"':input.guide==='engrave'?'stroke="#bd4e1e"':'stroke="#bd4e1e" stroke-dasharray="3 1"')+
   ' d="M'+p.map(([x,y])=>fmt(x-x0+4)+' '+fmt(y1-y+4)).join(' L')+(cut?' Z':'')+'"/>')
 return file('template.svg','<svg xmlns="http://www.w3.org/2000/svg" width="'+fmt(w+8)+'mm" height="'+fmt(h+8)+'mm" viewBox="0 0 '+fmt(w+8)+' '+fmt(h+8)+'" fill="none" stroke-width="0.2">'+d.join('')+'</svg>')
}
// Vector pages at actual size. One user space unit = 1/72 inch.
function pdf({outlines,folds,paper,guide}){
 const paths=lines({outlines,folds}),{w,h,x0,y0}=bounds(paths)
 const [pw,ph]=paper==='A4'?[210,297]:[215.9,279.4]
 const dw=pw-24,dh=ph-42,stepX=dw-8,stepY=dh-8
 const cols=Math.max(1,Math.ceil((w-8)/stepX)),rows=Math.max(1,Math.ceil((h-8)/stepY))
 check(cols*rows<=32,'Template exceeds 32 sheets. Use SVG or DXF.')
 check(paths.reduce((n,[p])=>n+p.length,0)*cols*rows<65000,'Reduce detail for tiled printing')
 const pt=x=>fmt(x*72/25.4)
 const objects=['<< /Type /Catalog /Pages 2 0 R >>','','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
 const ids=[]
 for(let y=rows-1;y>=0;y--)for(let x=0;x<cols;x++){
  const baseX=x0+x*stepX,baseY=y0+y*stepY
  const box=pt(12)+' '+pt(20)+' '+pt(dw)+' '+pt(dh)+' re '
  const label=(a,b,s)=>'BT /F 9 Tf '+pt(a)+' '+pt(b)+' Td ('+s+') Tj ET\n'
  let commands=label(12,ph-12,'Pocket Maker    /    Print at 100%    /    Column '+(x+1)+' of '+cols+'    Row '+(rows-y)+' of '+rows+'    /    8 mm overlap')
  commands+=label(12,10,(guide==='engrave'?'Black = cut    Orange = engrave    /    ':'Solid = cut    Dashed = fold or guide    /    ')+fmt(w)+' x '+fmt(h)+' mm')
  commands+=label(pw-76,10,'50 mm')+pt(pw-62)+' '+pt(11)+' m '+pt(pw-12)+' '+pt(11)+' l S\n'
  commands+='q 0.7 G 0.35 w '+box+'S '+box+'W n\n0.5 w\n'
  for(const [p,cut] of paths){
   commands+=cut?'0 G [] 0 d\n':guide==='engrave'?'0.7 0.25 0.1 RG [] 0 d\n':'0.7 0.25 0.1 RG [6 3] 0 d\n'
   commands+=p.map(([u,v],i)=>pt(u-baseX+12)+' '+pt(v-baseY+20)+(i?' l':' m')).join('\n')+(cut?' h S\n':' S\n')
  }
  commands+='Q\n'
  const id=objects.length+1
  ids.push(id+' 0 R')
  objects.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+pt(pw)+' '+pt(ph)+'] /Resources << /Font << /F 3 0 R >> >> /Contents '+(id+1)+' 0 R >>',
   '<< /Length '+commands.length+' >>\nstream\n'+commands+'endstream')
 }
 objects[1]='<< /Type /Pages /Count '+ids.length+' /Kids ['+ids.join(' ')+'] >>'
 let src='%PDF-1.4\n',offsets='0000000000 65535 f \n'
 objects.forEach((s,i)=>{offsets+=String(src.length).padStart(10,'0')+' 00000 n \n';src+=(i+1)+' 0 obj\n'+s+'\nendobj\n'})
 const count=objects.length+1
 return file('template.pdf',src+'xref\n0 '+count+'\n'+offsets+'trailer\n<< /Size '+count+' /Root 1 0 R >>\nstartxref\n'+src.length+'\n%%EOF\n')
}
export const artifact=obj({name:str(1,80),bytes:int(1,6000000),base64:str(4,8000000)})
const textInput=obj({text:str(1,2000000)})
export const exchange=[
 tool('cad.read_obj','Open a triangle OBJ','Read plain v and f lines including negative indices. Choose models in mm.',textInput,mesh,
  {text:'v 0 0 0\nv 10 0 0\nv 0 10 0\nf -3 -2 -1'},readObj),
 tool('cad.read_stl','Open a binary STL','Index exact float32 coordinates. Assumes millimeters and zero attribute fields.',obj({base64:str(1,2000000)}),mesh,{base64:stl({mesh:example}).base64},readStl),
 tool('cad.binary_stl','Save binary STL','Write float32 facets with calculated normals in mm. Check mesh closure separately.',obj({mesh}),artifact,{mesh:example},stl),
 tool('cad.three_mf','Save a 3MF model','Package vertices, indexed triangles, build item and millimeter units. Check mesh closure separately.',obj({mesh}),artifact,{mesh:example},printModel),
 tool('cad.dxf','Save a DXF template','Write closed CUT and open FOLD or ENGRAVE polylines in a minimal ASCII DXF. Set the reader to mm.',drawing,artifact,demo,dxf),
 tool('cad.read_dxf','Open a template DXF','Read the strict Maker ASCII POLYLINE subset in millimeters.',textInput,drawing,{text:new TextDecoder().decode(binary(dxf(demo).base64))},readDxf),
 tool('cad.svg','Save a scale drawing','Create a 1 to 1 vector template with mm units and dashed fold or continuous engraving guides.',drawing,artifact,demo,svg),
 tool('cad.pdf','Tile a pattern across pages','Print a full-size pattern with an 8 mm overlap and 50 mm check line on up to 32 pages.',
  obj({...drawing.properties,paper:choice('A4','Letter')},['guide']),artifact,{...demo,paper:'A4'},pdf)
]
