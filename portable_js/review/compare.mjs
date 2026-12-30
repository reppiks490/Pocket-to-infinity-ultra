import {readFileSync} from 'node:fs';
import {OPERATIONS as t} from '../../portable_transforms/transform_ops.mjs';
import {OPERATIONS as d} from '../../portable_diagram/diagram_ops.mjs';
import {isDeepStrictEqual} from 'node:util';
const cases=JSON.parse(readFileSync(0,'utf8'));
const ops={...t,...d};
let failures={}, first={};
for(const [name,args,expected] of cases){
 let actual;
 try {actual=ops[name](args)} catch(err){actual={error:String(err.message)}}
 if(!isDeepStrictEqual(JSON.parse(JSON.stringify(actual)),expected)){
  failures[name]=(failures[name]||0)+1;
  if(!first[name]){first[name]={args,expected,actual}}
 }
}
console.log(JSON.stringify({cases:cases.length,failures,passed:cases.length-Object.values(failures).reduce((a,v)=>a+v,0)}));
