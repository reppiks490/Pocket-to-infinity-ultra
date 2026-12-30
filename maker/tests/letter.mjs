import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'
import {deliver,execute} from '../engine.mjs'
import {letter} from '../letter.mjs'
import {validate} from '../schema.mjs'

const read=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8')
const raw=read('letter.mjs')
const sources=JSON.parse(read('letter_data/source.json'))
const terms=read('letter_data/LICENSE.txt').trim()
assert.ok(raw.includes(terms)&&terms.includes('National Bureau of Standards')&&terms.includes('James Hurt'))
const jhf=JSON.parse(raw.split('const fonts=')[1].split('\n}')[0]+'\n}')
const tools=new Map(letter.map(t=>[t.id.slice(7),t]))
let calls=0,refusals=0,comparisons=0,glyphs=0
function near(a,b){
 assert.ok(Math.abs(a-b)<1e-8*Math.max(1,Math.abs(b)),JSON.stringify({a,b}))
 comparisons++
}
function run(name,input={}){
 const t=tools.get(name)
 const result=validate(t.output,t.run(validate(t.input,{...t.example,...input})))
 let length=0
 for(const stroke of result.folds)for(let i=1;i<stroke.length;i++){
  const [x,y]=stroke[i], [u,v]=stroke[i-1]
  length+=Math.sqrt((x-u)**2+(y-v)**2)
 }
 assert.ok(length>0);near(result.strokeLength,length)
 calls++
 return result
}
function reject(name,input){
 assert.throws(()=>run(name,input))
 refusals++
}
for(const id of tools.keys()){
 run(id)
 reject(id,{extra:1})
}
assert.equal(tools.size,5)
assert.equal(Object.keys(jhf).length,4)
for(const source of sources.files.filter(f=>f.family)){
 const face=source.family
 const bytes=Buffer.from(jhf[face])
 assert.equal(bytes.length,source.size)
 assert.equal(createHash('sha256').update(bytes).digest('hex'),source.sha256)
 assert.equal(createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex'),source.sha)
 const rows=bytes.toString('ascii').trimEnd().split('\n')
 assert.equal(rows.length,96)
 // Independently reconstruct strokes by splitting on pen lifts and matching point pairs.
 for(const [i,row] of rows.entries()){
  assert.equal(row.length,8+2*parseInt(row.slice(5,8),10))
  if(!i||i===95)continue
  const text=String.fromCharCode(i+32)
  const r=run('line',{text,face,tracking:0,capHeight:21,align:'left'})
  const left=row.charCodeAt(8)-82
  const expected=row.slice(10).split(' R').map(s=>s.match(/../g).map(p=>[
   p.charCodeAt(0)-82-left,9-(p.charCodeAt(1)-82)]))
  assert.deepEqual(r.folds,expected)
  assert.equal(r.advance,row.charCodeAt(9)-82-left)
  glyphs++
 }
 const a=run('line',{text:'AB',face,tracking:.25,capHeight:12,align:'left'})
 const b=run('line',{text:'AB',face,tracking:1,capHeight:12,align:'left'})
 near(b.advance-a.advance,.75)
 const c=run('line',{text:'AB',face,tracking:.25,capHeight:12,align:'center'})
 const d=run('line',{text:'AB',face,tracking:.25,capHeight:12,align:'right'})
 near(a.folds[0][0][0]-c.folds[0][0][0],a.advance/2)
 near(a.folds[0][0][0]-d.folds[0][0][0],a.advance)
 const tag=run('tag',{text:'gY-j',face,width:35,height:12,hole:3,margin:2,capHeight:20})
 assert.equal(tag.outlines.length,2)
 for(const [x,y] of tag.outlines[1])near(Math.hypot(x-3.5,y-6),1.5)
 assert.ok(tag.actualCapHeight<20)
 for(const [x,y] of tag.folds.flat()){
  assert.ok(x>=7-1e-9&&x<=33+1e-9&&y>=2-1e-9&&y<=10+1e-9)
 }
 const arc=run('arc',{text:'AB',face,radius:25,capHeight:12,angle:35})
 const straight=run('line',{text:'AB',face,capHeight:12,tracking:0,align:'center'})
 assert.equal(arc.folds.length,straight.folds.length)
 for(let i=0;i<arc.folds.length;i++){
  const [x,y]=arc.folds[i][0]
  const [u,v]=straight.folds[i][0]
  near(Math.hypot(x,y),25+v)
  near(Math.atan2(x,y),35*Math.PI/180+u/25)
  for(const [x,y] of arc.folds[i]){
   assert.ok(Math.hypot(x,y)>=arc.innerRadius-1e-9&&Math.hypot(x,y)<=arc.outerRadius+1e-9)
  }
 }
}
const A=run('line',{text:'A',align:'left',tracking:0,capHeight:21})
assert.deepEqual(A.folds,[[[9,21],[1,0]],[[9,21],[17,0]],[[4,7],[14,7]]])
near(A.advance,18)
const labels=run('serial',{prefix:'R',count:5,columns:3,start:98,digits:3})
assert.deepEqual(labels.labels,['R098','R099','R100','R101','R102'])
assert.equal(labels.rows,2)
assert.deepEqual(labels.outlines.map(p=>p[0]),[[0,16],[44,16],[88,16],[0,0],[44,0]])
const dial=run('dial',{start:-50})
assert.deepEqual(dial.labels,['-50','-40','-30','-20','-10','0','10','20','30','40','50'])
assert.equal(dial.tickCount,51)
for(let i=0;i<dial.tickCount;i++){
 const [[x,y],[u,v]]=dial.folds[i]
 near(Math.atan2(x,y),(-135+270*i/50)*Math.PI/180)
 near(Math.hypot(x,y),54*(i%5 ? .87 : .8))
 near(Math.hypot(u,v),54*.95)
}
for(const text of ['',' ', '\n','π','Ē','\x7f','A'.repeat(97)])reject('line',{text})
reject('line',{face:'constructor'})
reject('line',{text:'A'.repeat(96),face:'Triplex'})
reject('line',{tracking:Infinity})
reject('arc',{radius:1})
reject('arc',{radius:1,text:'y',capHeight:6})
reject('tag',{margin:6,hole:10})
reject('tag',{width:10})
reject('tag',{width:13.01,hole:4,margin:3,text:'W'.repeat(20)})
reject('serial',{start:999})
reject('serial',{columns:10})
reject('serial',{count:48,prefix:'@'.repeat(12),face:'Triplex'})
reject('dial',{sweep:359})
reject('dial',{majorEvery:3})
reject('dial',{bore:90})
reject('dial',{divisions:240,majorEvery:1,face:'Triplex'})
let exportReads=0
for(const {id,example:args} of letter){
 const response=await deliver({steps:[{id,args}]})
 assert.deepEqual(response.skipped,[])
 const files=Object.fromEntries(response.outputs.map(f=>[f.name,Buffer.from(f.base64,'base64').toString('utf8')]))
 const svg=files['template.svg']
 assert.ok(!svg.includes('stroke-dasharray'))
 assert.equal(svg.match(/stroke="#bd4e1e"/g).length,response.result.folds.length)
 assert.equal(svg.match(/<path /g).length,response.result.outlines.length+response.result.folds.length)
 const pdf=files['template.pdf']
 assert.ok(pdf.includes('Orange = engrave')&&!pdf.includes('[6 3] 0 d'))
 const text=files['template.dxf']
 assert.ok(text.includes('ENGRAVE')&&!text.includes('FOLD'))
 const lifted=execute('cad.read_dxf',{text})
 assert.equal(lifted.guide,'engrave')
 assert.deepEqual(lifted.outlines,response.result.outlines)
 assert.deepEqual(lifted.folds,response.result.folds)
 exportReads+=3
}
console.log(JSON.stringify({letterTools:tools.size,dataFiles:4,printableNonspaceGlyphs:glyphs,calls,comparisons,refusals,exportReads}))
