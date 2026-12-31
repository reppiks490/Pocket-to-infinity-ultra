// Exact source static report contrast, with Node independent arithmetic.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
const [htmlPath,pyPath]=process.argv.slice(2);
const sha=b=>createHash('sha256').update(b).digest('hex');
const html=readFileSync(htmlPath);
assert.equal(sha(html),'97d3d9d6ab2f90852ee51379f725adc0fbcd45034ad8a5d58fd225a0b31e6f92');
assert.equal(sha(readFileSync(pyPath)),'ba476033189d1e87fe5c44d80fec8e6c96e896dca80eeb9564e5c8bc26c65021');
const themes=['light','dark','print'];
const blocks=[...html.toString('utf8').matchAll(/:root\{([^{}]+)\}/g)].map(x=>Object.fromEntries([...x[1].matchAll(/--([a-z]+):\s*(#[0-9a-f]{3,6})/gi)].map(y=>[y[1],y[2]])));
assert.equal(blocks.length,3);
const full=h=>h.length===4?'#'+[...h.slice(1)].map(x=>x+x).join(''):h;
const colors={},pairs=[];
for(let i=0;i<3;i++){
 const theme=themes[i];
 for(const [k,v] of Object.entries(blocks[i]))colors[theme+'-'+k]=full(v);
 for(const [fg,bg] of [['ink','bg'],['ink','paper'],['muted','paper'],['accent','paper']])pairs.push({id:theme+'-'+fg+'-'+bg,foreground:theme+'-'+fg,background:theme+'-'+bg,minimum:4.5});
}
pairs.push({id:'negative-same-color',foreground:'light-ink',background:'light-ink',minimum:4.5});
const input=JSON.stringify({colors,pairs});
const p=spawnSync('python3',['-B',pyPath],{input,encoding:'utf8'});assert.equal(p.status,0,p.stderr);const result=JSON.parse(p.stdout);assert.equal(result.input_sha256,sha(input));
function lum(h){
 const values=[1,3,5].map(i=>Number.parseInt(h.slice(i,i+2),16)/255).map(v=>v<=0.04045?v/12.92:Math.pow((v+.055)/1.055,2.4));
 return values.reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0);
}
const rows=pairs.map((pair,i)=>{
 const a=lum(colors[pair.foreground]),b=lum(colors[pair.background]);const ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
 const actual=result.pairs[i];assert.equal(actual.id,pair.id);assert.ok(Math.abs(actual.ratio-ratio)<1e-8);assert.equal(actual.meets_minimum,ratio>=pair.minimum);
 return {...pair,actual_ratio:actual.ratio,meets:actual.meets_minimum};
});
assert.equal(rows.filter(x=>x.meets).length,12);assert.equal(rows.at(-1).actual_ratio,1);
console.log(JSON.stringify({grade:'actual calculated static contrast only; rendered accessibility NOT_RUN',report_sha256:sha(html),palette_sha256:sha(readFileSync(pyPath)),node:process.version,input_sha256:sha(input),criterion:4.5,rows,min_real_ratio:Math.min(...rows.slice(0,-1).map(x=>x.actual_ratio)),limitations:'Opaque declared tokens only. Decorative border not classified as text; no focus, layout, print or user stylesheet certification.'},null,2));
