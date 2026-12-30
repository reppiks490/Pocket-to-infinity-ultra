// Human-readable working tables reuse the last completed and validated result.
function sheetRows(id,r,args){
 if(id==='ref.constants')return ['Physical constants',['Quantity','Value','Unit','Uncertainty','Source line'],
  r.records.map(t=>[t.name,t.raw,t.unit,t.uncertainty,t.line]),r.edition+' · '+r.matches+' matches. Source lines refer to the bundled NIST table.']
 if(id==='mark.panel')return ['Panel stations',['Station','Symbol','Bore X mm','Bore Y mm','Icon X mm','Icon Y mm'],
  r.stations.map((s,i)=>[i+1,args.icons?.[i]??'Bound symbol',...s.boreCenter,...s.iconCenter]),
  'Coordinates run right and up from the bottom left. Check the bore diameter, hardware clearance and scale.']
 if(id==='shop.bars')return ['Stock cutting list',['Bar','Part','Copy','Start mm','Length mm','Offcut mm'],
  r.bars.flatMap((b,i)=>b.cuts.map(c=>[i+1,c.name,c.copy,c.start,c.length,b.offcut])),
  r.count+' bars. The offcut is per bar and repeats for every row on it. Minimum '+(r.proven?'proved.':'unconfirmed.') ]
 if(id==='shop.guillotine')return ['Cut sequence',['Step','Source','Axis','Offset mm','Length mm','Keep','Rest'],
  r.cuts.map((c,i)=>[i+1,c.source,c.axis,c.offset,c.length,c.keep,c.rest??'—']),
  'Offsets are relative to the source rectangle. Keep and Rest identify the rectangles created by that cut. Use the project ZIP for the complete cut tree.']
 if(r.placements)return ['Panel layout',['Part','Copy','Sheet','X mm','Y mm','Width mm','Height mm','Rotated'],
  r.placements.map(p=>[p.name,p.copy,p.sheet,p.x,p.y,p.width,p.height,p.rotated?'Yes':'No']),
  'Coordinates start at the sheet origin. Dimensions reflect the placement orientation. Check grain and kerf before cutting.']
 if(r.parts)return ['Panel sizes',['Part','Width mm','Height mm','Quantity'],r.parts.map(p=>[p.name,p.width,p.height,p.quantity])]
 if(r.pieces)return ['Stock requirements',['Part','Length mm','Quantity'],r.pieces.map(p=>[p.name,p.length,p.quantity])]
 if(id==='letter.serial')return ['Label checklist',['Position','Label'],r.labels.map((v,i)=>[i+1,v])]
}
function createSheet(){
 const {made,plan}=current
 const step=plan.steps.at(-1),host=$('sheet')
 const data=sheetRows(step.id,made.result,step.args||{})
 host.replaceChildren()
 host.hidden=!data
 if(!data)return
 const [title,columns,rows,note='']=data
 const table=el('table')
 function fill(row,values,tag){
  for(const value of values){
   const cell=el(tag,String(value))
   if(tag==='th')cell.scope='col'
   row.append(cell)
  }
 }
 fill(table.createTHead().insertRow(),columns,'th')
 const body=table.createTBody()
 for(const row of rows)fill(body.insertRow(),row,'td')
 const scroll=el('div')
 scroll.className='scroll';scroll.tabIndex=0
 scroll.append(table)
 const caption=el('p',note)
 const header=el('h2',title)
 const reference=el('small',step.id+' · SHA-256 '+made.receipts.at(-1).outputHash)
 const actions=el('div')
 actions.className='row'
 function link(id,ext,title,content,type){
  const a=el('a',title)
  a.download='Pocket-'+step.id+'.'+ext;a.id=id
  a.href=URL.createObjectURL(new Blob([content],{type:type+';charset=utf-8'}))
  urls.push(a.href)
  actions.append(a)
 }
 function quote(v){
  // Protect spreadsheet users, including cells with hidden leading characters.
  let s=String(v)
  if(typeof v==='string'&&/^(?:[\s\u0000-\u001f\u007f-\u009f\ufeff]*[=+\-@＝＋－＠]|[\t\r\n])/u.test(s))s="'"+s
  return '"'+s.replaceAll('"','""')+'"'
 }
 const csv=[columns,...rows].map(row=>row.map(quote).join(',')).join('\r\n')+'\r\n'
 link('sheetCsv','csv','CSV',csv,'text/csv')
 const html='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>Pocket Maker</title><style>body{font:14px system-ui;margin:4%;color:#152036}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}tr{break-inside:avoid}td,th{text-align:left;padding:7px;border:1px solid #aec1cd;overflow-wrap:anywhere}th{background:#e4f5f0}small{overflow-wrap:anywhere}h2{color:#075454}@media print{body{font-size:10pt;margin:0}}</style></head><body><strong>Pocket to Infinity · Maker</strong>'+header.outerHTML+caption.outerHTML+table.outerHTML+'<p>'+reference.outerHTML+'</p></body></html>'
 link('sheetPrint','html','Print sheet',html,'text/html')
 host.append(header,caption,scroll,actions)
}
