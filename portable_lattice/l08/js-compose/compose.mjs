// Independent portable typed selected crosswalk composition.
export const MAX_BYTES=1048576;
const MAX_OUTPUT=2*1024*1024;
const encoder=new TextEncoder(),MAX_CATEGORIES=256,MAX_EDGES=2048,MAX_VERSIONS=32;
const fail=()=>{throw new Error('INVALID_INPUT')};
const blank=/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]*$/u;
function exact(o,keys){
 if(o===null||typeof o!=='object'||Array.isArray(o)||![Object.prototype,null].includes(Object.getPrototypeOf(o)))fail();
 const own=Reflect.ownKeys(o);if(own.length!==keys.length||keys.some(k=>!Object.hasOwn(o,k)||!Object.hasOwn(Object.getOwnPropertyDescriptor(o,k),'value')))fail();
}
function text(v){
 if(typeof v!=='string'||v.length>512||encoder.encode(v).length>512)fail();
 for(let i=0;i<v.length;i++){
  const c=v.charCodeAt(i);
  if(c>=0xd800&&c<=0xdbff){if(++i===v.length||v.charCodeAt(i)<0xdc00||v.charCodeAt(i)>0xdfff)fail()}
  else if(c>=0xdc00&&c<=0xdfff)fail();
 }
 return v;
}
function version(v){text(v);if(blank.test(v))fail();return v}
function integer(v){if((v<0n?-v:v).toString(2).length>2048)fail();return v}
const cat=v=>{
 switch(typeof v){
  case 'boolean':return {type:'boolean',value:v};
  case 'bigint':return {type:'integer',value:integer(v)};
  case 'number':if(!Number.isFinite(v))fail();return {type:'real',value:v===0?0:v};
  case 'string':return {type:'string',value:text(v)};
  default:fail();
 }
};
function tagged(c){return {type:c.type,value:c.type==='integer'?String(c.value):c.value}}
function token(c){return JSON.stringify(tagged(c))}
function pyOrder(a,b){
 const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
 for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length;
}
function cmp(a,b){
 if(a.type!==b.type)return a.type<b.type?-1:1;
 if(a.type==='string')return pyOrder(a.value,b.value);
 return a.value<b.value?-1:a.value>b.value?1:0;
}
function vocab(rows){
 if(!Array.isArray(rows)||rows.length<1||rows.length>MAX_CATEGORIES)fail();
 const m=new Map();
 for(const raw of rows){const c=cat(raw),k=token(c);if(m.has(k))fail();m.set(k,c)}
 return m;
}
function sortedKeys(m){return [...m.keys()].sort((x,y)=>cmp(m.get(x),m.get(y)))}
function reversed(mapping,b,a){
 const rev=new Map();for(const [x,y] of mapping){if(!rev.has(y))rev.set(y,[]);rev.get(y).push(x)}
 for(const list of rev.values())list.sort((x,y)=>cmp(a.get(x),a.get(y)));
 return new Map([...rev].sort((x,y)=>cmp(b.get(x[0]),b.get(y[0]))));
}
const actual=rev=>[...rev.values()].every(xs=>xs.length===1)?'one_to_one':'many_to_one';
const losses=(rev,source,target)=>[...rev].filter(([,xs])=>xs.length>1)
 .map(([y,xs])=>({target:tagged(target.get(y)),sources:xs.map(x=>tagged(source.get(x))),source_count:xs.length}));
function stage(spec){
 exact(spec,['source_vocab','target_vocab','selected_version','cardinality','edges']);
 const a=vocab(spec.source_vocab),b=vocab(spec.target_vocab),sel=version(spec.selected_version),mode=spec.cardinality;
 if(!['one_to_one','many_to_one'].includes(mode)||!Array.isArray(spec.edges)||spec.edges.length>MAX_EDGES)fail();
 const versions=new Map([[sel,[]]]);
 for(const e of spec.edges){
  exact(e,['source','target','version']);
  const v=version(e.version),x=token(cat(e.source)),y=token(cat(e.target));
  if(!versions.has(v)){if(versions.size>=MAX_VERSIONS)fail();versions.set(v,[])}
  versions.get(v).push([x,y]);
 }
 function check(rows){
  const pairs=new Set(),f=new Map(),r=new Map();let valid=rows.length>0;
  for(const [x,y] of rows){
   const pair=JSON.stringify([x,y]);
   if(pairs.has(pair))valid=false;pairs.add(pair);
   if(!a.has(x)||!b.has(y)){valid=false;continue}
   if(!f.has(x))f.set(x,new Set());f.get(x).add(y);
   if(!r.has(y))r.set(y,new Set());r.get(y).add(x);
  }
  if(f.size!==a.size||r.size!==b.size||[...f.values()].some(v=>v.size>1)||
     (mode==='one_to_one'&&[...r.values()].some(v=>v.size>1)))valid=false;
  return {valid,forward:f,counts:{edges:rows.length,unique_valid_edges:[...f.values()].reduce((s,x)=>s+x.size,0),
                                     mapped_sources:f.size,covered_targets:r.size}};
 }
 const chosen=check(versions.get(sel));if(!chosen.valid)fail();
 const other=[...versions].filter(([v])=>v!==sel).map(([,rows])=>check(rows));
 const mapping=new Map([...chosen.forward].map(([k,v])=>[k,[...v][0]]));
 return {a,b,mapping,rev:reversed(mapping,b,a),evidence:{selected_version:sel,cardinality:mode,selected_counts:chosen.counts,
    other_version_count:other.length,other_invalid_version_count:other.filter(x=>!x.valid).length}};
}
function ascii(v){return JSON.stringify(v).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'))}
function budget(v){
 if(typeof v==='bigint')return String(v).length;
 if(typeof v==='number')return 32; // conservative finite binary64 canonical budget
 if(typeof v==='string')return ascii(v).length;
 if(typeof v==='boolean'||v===null)return 5;
 if(Array.isArray(v))return 2+v.reduce((s,x)=>s+budget(x)+1,0);
 return 2+Object.keys(v).reduce((s,k)=>s+budget(k)+budget(v[k])+2,0);
}
export function compose(q){
 exact(q,['a_to_b','b_to_c']);
 const one=stage(q.a_to_b),two=stage(q.b_to_c);
 if(budget(q)>MAX_BYTES)fail();
 const a=one.a,b=one.b,b2=two.a,c=two.b;
 if(b.size!==b2.size||[...b.keys()].some(k=>!b2.has(k)))fail();
 const final=new Map(sortedKeys(a).map(x=>[x,two.mapping.get(one.mapping.get(x))]));
 const rev3=reversed(final,c,a);
 const witnesses=sortedKeys(a).map(x=>({source:tagged(a.get(x)),middle:tagged(b.get(one.mapping.get(x))),target:tagged(c.get(final.get(x)))}));
 const a1=actual(one.rev),a2=actual(two.rev),a3=actual(rev3);
 const result={counts:{a_categories:a.size,b_categories:b.size,c_categories:c.size,witnesses:witnesses.length,final_mappings:final.size},
  middle_vocab_exact_typed_match:true,cardinality:{a_to_b_declared:q.a_to_b.cardinality,a_to_b_actual:a1,
    b_to_c_declared:q.b_to_c.cardinality,b_to_c_actual:a2,a_to_c_actual:a3},
  witnesses,final_mappings:sortedKeys(a).map(x=>({source:tagged(a.get(x)),target:tagged(c.get(final.get(x)))})),
  loss_groups:{a_to_b:losses(one.rev,a,b),b_to_c:losses(two.rev,b2,c),a_to_c:losses(rev3,a,c)},
  category_reductions:{a_to_b:a.size-b.size,b_to_c:b.size-c.size,a_to_c:a.size-c.size},
  inverse:a3==='one_to_one'?[...rev3].map(([y,xs])=>({target:tagged(c.get(y)),source:tagged(a.get(xs[0]))})):null,
  stage_audits:{a_to_b:one.evidence,b_to_c:two.evidence}};
 if(budget(result)>MAX_OUTPUT)fail();return result;
}
// Strict lexical parser: integer tokens become BigInt, real tokens Number.
export function parseRequest(s){
 if(typeof s!=='string'||encoder.encode(s).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&' \t\r\n'.includes(s[i]))i++};
 function str(){
  if(s[i]!=='"')fail();const start=i++;
  while(i<s.length){const c=s[i++];if(c==='\\'){if(i>=s.length)fail();i++}
   else if(c==='"'){try{return JSON.parse(s.slice(start,i))}catch{fail()}}}
  fail();
 }
 function read(depth){
  if(depth>32)fail();ws();const c=s[i];
  if(c==='"')return str();
  if(c==='{'){i++;ws();const o=Object.create(null),seen=new Set();if(s[i]==='}'){i++;return o}
   while(true){ws();const k=str();if(seen.has(k))fail();seen.add(k);ws();if(s[i++]!==':')fail();o[k]=read(depth+1);ws();
    if(s[i]==='}'){i++;return o}if(s[i++]!==',')fail()}}
  if(c==='['){i++;ws();const a=[];if(s[i]===']'){i++;return a}
   while(true){a.push(read(depth+1));ws();if(s[i]===']'){i++;return a}if(s[i++]!==',')fail()}}
  for(const [t,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(t,i)){i+=t.length;return v}
  const m=/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/.exec(s.slice(i,i+621));
  if(!m||m[0].length>620)fail();i+=m[0].length;if(/[0-9.eE]/.test(s[i]??''))fail();
  if(!/[.eE]/.test(m[0]))return integer(BigInt(m[0]));
  const v=Number(m[0]);if(!Number.isFinite(v))fail();return v;
 }
 const result=read(0);ws();if(i!==s.length)fail();return result;
}
