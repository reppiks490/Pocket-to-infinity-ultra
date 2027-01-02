// Pure exact typed-path shape comparison, never emits scalar payload values.
export const MAX_BYTES=1048576;
const encoder=new TextEncoder(),MAX_DEPTH=24,MAX_NODES=20000,MAX_PATHS=4096,MAX_DOCUMENTS=1000,MAX_OBJECT_FIELDS=128,MAX_ARRAY_ITEMS=1000,MAX_KEY=128,MAX_TEXT=4096,EMPTY='uncomparable_empty_dataset';
const fail=()=>{throw Error('INVALID_INPUT')};
// WeakMap brands parse-derived numeric categories without retaining payload values.
const numeric=new WeakMap();
function numberToken(kind){const t=Object.freeze(Object.create(null));numeric.set(t,kind);return t}
const cp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];return x.length-y.length};
function pathCmp(a,b){for(let i=0;i<Math.min(a.length,b.length);i++){const [x,v]=a[i],[y,w]=b[i];if(x!==y)return x<y?-1:1;const d=x==='index'?v-w:cp(v,w);if(d)return d}return a.length-b.length}
const segments=p=>p.map(([tag,value])=>({[tag]:value}));
function text(s,max){if(typeof s!=='string'||s.length>max||/[\ud800-\udfff]/u.test(s))fail();const n=encoder.encode(s).length;if(n>max)fail();return n}
function plain(v){return v!==null&&typeof v==='object'&&!Array.isArray(v)&&[Object.prototype,null].includes(Object.getPrototypeOf(v))&&!numeric.has(v)}
function kind(v){if(v===null)return 'null';if(typeof v==='boolean')return 'boolean';if(typeof v==='string')return 'string';if(typeof v==='object'&&numeric.has(v))return numeric.get(v);if(Array.isArray(v)){if(v.length>MAX_ARRAY_ITEMS)fail();return 'array'}if(plain(v)){if(Object.keys(v).length>MAX_OBJECT_FIELDS)fail();return 'object'}fail()}
function snapshot(c,docs){c=c||Object.create(null);const types=Object.fromEntries(Object.keys(c).filter(k=>!['empty_objects','empty_arrays'].includes(k)).sort().map(k=>[k,c[k]])),present=Object.values(types).reduce((a,b)=>a+b,0);return {present,absent:docs-present,types,empty_objects:c.empty_objects||0,empty_arrays:c.empty_arrays||0}}
function rate(bn,bd,an,ad){if(!bd||!ad)return EMPTY;const d=an*bd-bn*ad;return d>0?'increased':d<0?'decreased':'unchanged'}
export function compare(q){
 if(!plain(q)||Reflect.ownKeys(q).length!==3||!['before','after','mode'].every(k=>Object.hasOwn(q,k)))fail();
 const mode=q.mode;if(!['value','documents'].includes(mode))fail();
 function docs(v){if(mode==='value')return [v];if(!Array.isArray(v)||v.length>MAX_DOCUMENTS)fail();return v}
 const bdocs=docs(q.before),adocs=docs(q.after),bn=bdocs.length,an=adocs.length,paths=new Map(),b=new Map(),a=new Map();
 let nodes=0,payload_bytes=0,path_bytes=0;
 function budgetPayload(n){payload_bytes+=n;if(payload_bytes>MAX_BYTES)fail()}
 function pathBudget(path){const key=JSON.stringify(segments(path));if(!paths.has(key)){paths.set(key,path);path_bytes+=encoder.encode(key).length;if(paths.size>MAX_PATHS||path_bytes>MAX_BYTES)fail()}return key}
 function walk(v,p,counts){
  if(p.length>MAX_DEPTH||++nodes>MAX_NODES)fail();const key=pathBudget(p),k=kind(v);
  if(k==='string')budgetPayload(text(v,MAX_TEXT));
  if(!counts.has(key))counts.set(key,Object.create(null));const c=counts.get(key);c[k]=(c[k]||0)+1;
  if(k==='object'){
   const keys=Object.keys(v);if(!keys.length)c.empty_objects=(c.empty_objects||0)+1;
   for(const f of keys){budgetPayload(text(f,MAX_KEY));walk(v[f],[...p,['key',f]],counts)}
  }else if(k==='array'){
   if(!v.length)c.empty_arrays=(c.empty_arrays||0)+1;
   for(let i=0;i<v.length;i++){if(!Object.hasOwn(v,i))fail();walk(v[i],[...p,['index',i]],counts)}
  }
 }
 pathBudget([]);for(const v of bdocs)walk(v,[],b);const nodes_before=nodes;for(const v of adocs)walk(v,[],a);const nodes_after=nodes-nodes_before;
 const comparison_available=Boolean(bn&&an),result=[];
 for(const [key,path] of [...paths].sort(([,x],[,y])=>pathCmp(x,y))){
  const before=snapshot(b.get(key),bn),after=snapshot(a.get(key),an);
  const presence_change=!comparison_available?EMPTY:!before.present?'introduced':!after.present?'removed':'observed_on_both_sides';
  const types_added=comparison_available?Object.keys(after.types).filter(k=>!Object.hasOwn(before.types,k)).sort():[],types_removed=comparison_available?Object.keys(before.types).filter(k=>!Object.hasOwn(after.types,k)).sort():[];
  result.push({path:segments(path),before,after,presence_change,types_added,types_removed,absent_rate_change:rate(before.absent,bn,after.absent,an),null_rate_change:rate(before.types.null||0,bn,after.types.null||0,an)});
 }
 return {schema:'pocket.lattice.l15.nested_json_shape.v1',observation_only:true,mode,documents_before:bn,documents_after:an,nodes_before,nodes_after,comparison_available,paths:result};
}
export function parseRequest(s){
 if(typeof s!=='string'||encoder.encode(s).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&/[ \r\n\t]/.test(s[i]))i++};
 function str(){if(s[i]!=='"')fail();const a=i++;while(i<s.length){const c=s[i++];if(c==='"'){try{return JSON.parse(s.slice(a,i))}catch{fail()}}if(c==='\\')i++}fail()}
 const number=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;
 function value(depth){
  if(depth>128)fail();ws();const c=s[i];if(c==='"')return str();
  if(c==='{'){i++;ws();const o=Object.create(null);if(s[i]==='}'){i++;return o}while(true){ws();const k=str();if(Object.hasOwn(o,k))fail();ws();if(s[i++]!==':')fail();o[k]=value(depth+1);ws();const d=s[i++];if(d==='}')return o;if(d!==',')fail()}}
  if(c==='['){i++;ws();const a=[];if(s[i]===']'){i++;return a}while(true){a.push(value(depth+1));ws();const d=s[i++];if(d===']')return a;if(d!==',')fail()}}
  for(const [k,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(k,i)){i+=k.length;return v}
  number.lastIndex=i;const m=number.exec(s);if(!m)fail();const token=m[0],isReal=/[.eE]/.test(token),n=Number(token);
  if(isReal?!Number.isFinite(n):token.length>17||!Number.isSafeInteger(n))fail();i+=token.length;return numberToken(isReal?'real':'integer');
 }
 const q=value(0);ws();if(i!==s.length)fail();return q;
}
