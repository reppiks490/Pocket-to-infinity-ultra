// Pure three-state missingness/co-occurrence audit; only field names and counts.
export const MAX_BYTES=1048576,MAX_OUTPUT=4194304;
const MAX_ROWS=1000,MAX_COLUMNS=32,MAX_FIELDS=128,MAX_KEY=128,MAX_TEXT=4096;
const states=['MISSING','NULL','OBSERVED'],encoder=new TextEncoder(),fail=()=>{throw Error('INVALID_INPUT')};
function plain(o){return o!==null&&typeof o==='object'&&!Array.isArray(o)&&[Object.prototype,null].includes(Object.getPrototypeOf(o))}
function text(s,max){if(typeof s!=='string'||s.length>max||/[\ud800-\udfff]/u.test(s)||encoder.encode(s).length>max)fail()}
function scalar(s){if(s===null||typeof s==='boolean'||Number.isSafeInteger(s))return;if(typeof s==='string'){text(s,MAX_TEXT);return}fail()}
function arr(a,max,min=0){if(!Array.isArray(a)||a.length>max||a.length<min||Reflect.ownKeys(a).length!==a.length+1)fail();for(let i=0;i<a.length;i++)if(!Object.hasOwn(a,i)||!Object.hasOwn(Object.getOwnPropertyDescriptor(a,i),'value'))fail()}
export function report(q){
 if(!plain(q)||Reflect.ownKeys(q).length!==2||!Object.hasOwn(q,'rows')||!Object.hasOwn(q,'columns'))fail();
 const {rows,columns}=q;arr(columns,MAX_COLUMNS,1);arr(rows,MAX_ROWS);
 for(const c of columns)text(c,MAX_KEY);const fields=new Set(columns);if(fields.size!==columns.length)fail();
 const patterns=new Map();let budget=MAX_BYTES;
 for(const row of rows){
  if(!plain(row)||Reflect.ownKeys(row).length>MAX_FIELDS)fail();
  for(const f of Reflect.ownKeys(row)){text(f,MAX_KEY);const d=Object.getOwnPropertyDescriptor(row,f);if(!d.enumerable||!Object.hasOwn(d,'value'))fail();scalar(d.value);fields.add(f);if(fields.size>MAX_FIELDS)fail()}
  budget-=encoder.encode(JSON.stringify(row)).length;if(budget<0)fail();
  const p=columns.map(c=>!Object.hasOwn(row,c)?0:row[c]===null?1:2).join('');
  patterns.set(p,(patterns.get(p)||0)+1);
 }
 const n=rows.length,column_counts=[],pairs=[];
 for(let i=0;i<columns.length;i++){
  const count=[0,0,0];for(const [p,k] of patterns)count[Number(p[i])]+=k;
  const [absent,nu,observed]=count;
  column_counts.push({column:columns[i],denominator:n,absent,null:nu,observed,unobserved:absent+nu});
 }
 for(let i=0;i<columns.length;i++)for(let j=i+1;j<columns.length;j++){
  const m=Array.from({length:3},()=>[0,0,0]);for(const [p,k] of patterns)m[Number(p[i])][Number(p[j])]+=k;
  const joint_missing_breakdown={absent_absent:m[0][0],absent_null:m[0][1],null_absent:m[1][0],null_null:m[1][1]};
  const joint_missing=Object.values(joint_missing_breakdown).reduce((a,b)=>a+b,0),both_observed=m[2][2],exactly_one_missing=n-joint_missing-both_observed;
  pairs.push({left:columns[i],right:columns[j],denominator:n,joint_missing,joint_missing_breakdown,either_missing:joint_missing+exactly_one_missing,exactly_one_missing,both_observed,states:Object.fromEntries(states.map((s,a)=>[s,Object.fromEntries(states.map((t,b)=>[t,m[a][b]]))]))});
 }
 return {schema:'pocket.lattice.l06.missingness_cooccurrence.v1',observation_only:true,columns:[...columns],row_count:n,column_counts,patterns:[...patterns].sort(([a],[b])=>a<b?-1:a>b?1:0).map(([p,count])=>({states:[...p].map(x=>states[Number(x)]),count})),pairs};
}
export function parseRequest(s){
 if(typeof s!=='string'||new TextEncoder().encode(s).length>MAX_BYTES)fail();
 let i=0;const ws=()=>{while(i<s.length&&/[ \r\n\t]/.test(s[i]))i++};
 function str(){const a=i++;while(i<s.length){const c=s[i++];if(c==='"')return JSON.parse(s.slice(a,i));if(c==='\\')i++}fail()}
 function value(depth){if(depth>12)fail();ws();const c=s[i];if(c==='"')return str();if(c==='{'||c==='['){i++;ws();const obj=c==='{',o=obj?Object.create(null):[],end=obj?'}':']';if(s[i]===end){i++;return o}while(true){ws();if(obj){if(s[i]!=='"')fail();const k=str();if(Object.hasOwn(o,k))fail();ws();if(s[i++]!==':')fail();o[k]=value(depth+1)}else{o.push(value(depth+1));if(o.length>10000)fail()}ws();if(s[i]===end){i++;return o}if(s[i++]!==',')fail()}}
 for(const [k,v] of [['true',true],['false',false],['null',null]])if(s.startsWith(k,i)){i+=k.length;return v}
 const m=/^-?(?:0|[1-9][0-9]*)/.exec(s.slice(i));if(!m||m[0].length>17)fail();i+=m[0].length;const x=Number(m[0]);if(!Number.isSafeInteger(x))fail();return x===0?0:x}
 const out=value(0);ws();if(i!==s.length)fail();return out;
}
