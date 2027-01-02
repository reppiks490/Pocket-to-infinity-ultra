// Fixed parsed synthetic literal source identity oracle, no external file dispatch.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const v=JSON.parse(readFileSync(0,'utf8'));
if(!Array.isArray(v)||v.length>128)throw Error('bounds');
const f=(d)=>{
 try{
  if(!Array.isArray(d.header)||!Array.isArray(d.parts)||d.parts.length>512)throw Error('shape');
  const rows=[];
  for(const [i,p] of d.parts.entries()){
   if(p.part!==i+1||p.start!==rows.length||p.end_exclusive-p.start!==p.rows.length||JSON.stringify(p.header)!==JSON.stringify(d.header))throw Error('part');
   rows.push(...p.rows);
  }
  if(rows.length!==d.data_rows||rows.length>512)throw Error('count');
  const grid={header:d.header,rows};
  const hash=createHash('sha256').update(JSON.stringify(grid),'utf8').digest('hex');
  if(hash!==d.source_sha256)throw Error('digest');
  return {hash,rows:rows.length,units:[...grid.header,...rows.flat()].reduce((a,s)=>a+s.length,0)};
 }catch{return null}
};
console.log(JSON.stringify(v.map(f)));
