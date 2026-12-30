import fs from 'node:fs';import assert from 'node:assert/strict';import {compute} from './locale.mjs';
let positive=0,refusal=0;
for(const c of JSON.parse(fs.readFileSync(process.argv[2]))){
 if(c.status==='REFUSED'){assert.throws(()=>compute(c.route,c.arguments));refusal++}else{assert.deepEqual(compute(c.route,c.arguments),c.result);positive++}
}
let intl=0;
for(const locale of ['en-US','de-DE','fr-FR','hi-IN'])for(const style of ['decimal','percent'])for(const value of ['1.25','1234567.25','-9.125','0','0.125'])for(const places of [0,2,3]){
 const expected=new Intl.NumberFormat(locale,{style,minimumFractionDigits:places,maximumFractionDigits:places,useGrouping:true}).format(Number(value));
 assert.equal(compute('locale.decimal_format',{value,locale,style,places,grouping:true}).formatted,expected);intl++
}
console.log({positive,refusal,intl});
