// Independent stable-ID comparison reference on bounded parsed synthetic snapshots.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
const cases=JSON.parse(readFileSync(0,'utf8'));
if(!Array.isArray(cases)||cases.length>512)throw Error("bounds");
const digest=t=>createHash('sha256').update(JSON.stringify({header:t.header,rows:t.rows.map(x=>({cells:x.cells,id:x.id}))}),'utf8').digest('hex');
function reference(d){
 const a=d.before,b=d.after,idsA=a.rows.map(x=>x.id),idsB=b.rows.map(x=>x.id);
 const A=new Map(a.rows.map(x=>[x.id,x.cells])),B=new Map(b.rows.map(x=>[x.id,x.cells]));
 const shared=idsA.filter(i=>B.has(i)),orderB=idsB.filter(i=>A.has(i));
 let modified=0,changed=0;
 for(const i of shared){let c=A.get(i).reduce((n,v,j)=>n+Number(v!==B.get(i)[j]),0);modified+=Number(c>0);changed+=c;}
 return {before_sha256:digest(a),after_sha256:digest(b),counts:{added:idsB.filter(i=>!A.has(i)).length,removed:idsA.filter(i=>!B.has(i)).length,modified,unchanged:shared.length-modified},shared_changed_cells:changed,shared_rank_changed_rows:shared.filter((i,j)=>i!==orderB[j]).length};
}
console.log(JSON.stringify(cases.map(reference)));
