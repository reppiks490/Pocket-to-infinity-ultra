/** Independent lexical JSON typed wildcard shape mathematics. No Node imports. */
export const MAX_BYTES=1048576;
const MAX_DEPTH=24,MAX_NODES=20000,MAX_PATHS=4096,MAX_DOCS=1000,MAX_OUTPUT=4194304-512;
const EMPTY="uncomparable_empty_dataset", enc=new TextEncoder();
function fail(){throw new Error("invalid_shape_request");}
function validText(v,max){
  if(typeof v!=="string"||v.length>max)fail();
  for(const c of v){const n=c.codePointAt(0);if(n>=0xd800&&n<=0xdfff)fail();}
  const n=enc.encode(v).length;if(n>max)fail();return n;
}
function parse(text){
  if(typeof text!=="string"||text.length>MAX_BYTES||enc.encode(text).length>MAX_BYTES)fail();
  let p=0,nodes=0;const numeric=/-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?/y;
  const space=()=>{while(p<text.length&&" \t\r\n".includes(text[p]))p++;};
  function string(){
    if(text[p]!=='"')fail();const start=p++;
    while(p<text.length){
      const c=text[p++];if(c==='"'){const v=JSON.parse(text.slice(start,p));validText(v,4096);return v;}
      if(c==="\\"){if(p>=text.length)fail();p++;}
    }
    fail();
  }
  function value(depth){
    if(depth>30||++nodes>MAX_NODES+10)fail();
    space();const c=text[p];
    if(c==='"')return {kind:"string",value:string()};
    if(c==="{"){
      p++;space();const map=new Map();
      if(text[p]==="}"){p++;return {kind:"object",value:map};}
      for(;;){
        space();const k=string();if(map.has(k)||map.size>=128)fail();
        space();if(text[p++]!==":")fail();map.set(k,value(depth+1));space();
        const sep=text[p++];if(sep==="}")return {kind:"object",value:map};if(sep!==",")fail();
      }
    }
    if(c==="["){
      p++;space();const a=[];
      if(text[p]==="]"){p++;return {kind:"array",value:a};}
      for(;;){if(a.length>=1000)fail();a.push(value(depth+1));space();const sep=text[p++];if(sep==="]")return {kind:"array",value:a};if(sep!==",")fail();}
    }
    for(const [literal,kind] of [["null","null"],["true","boolean"],["false","boolean"]]){
      if(text.startsWith(literal,p)){p+=literal.length;return {kind};}
    }
    numeric.lastIndex=p;const m=numeric.exec(text);
    if(m){
      const raw=m[0],real=/[.eE]/.test(raw);p=numeric.lastIndex;
      if(raw.length>(real?512:17))fail();
      const n=Number(raw);
      if(!Number.isFinite(n)||(!real&&!Number.isSafeInteger(n)))fail();
      return {kind:real?"real":"integer"};
    }
    fail();
  }
  const out=value(0);space();if(p!==text.length)fail();return out;
}
function cmp(a,b){
  const x=Array.from(a,c=>c.codePointAt(0)),y=Array.from(b,c=>c.codePointAt(0));
  for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i]-y[i];
  return x.length-y.length;
}
const segments=path=>path.map(([tag,val])=>({[tag]:val}));
function comparePath(a,b){
  for(let i=0;i<Math.min(a.length,b.length);i++){
    const tag=cmp(a[i][0],b[i][0]);if(tag)return tag;
    if(a[i][0]==="key"){const k=cmp(a[i][1],b[i][1]);if(k)return k;}
  }
  return a.length-b.length;
}
function blank(){return {occurrences:0,documents_present:0,documents_with_null:0,documents_with_nonnull:0,types:{},empty_objects:0,empty_arrays:0};}
function addPath(map,counts,path){
  const token=JSON.stringify(segments(path));
  if(!map.has(token)){
    map.set(token,path);counts.bytes+=enc.encode(token).length;
    if(map.size>MAX_PATHS||counts.bytes>MAX_BYTES)fail();
  }
  return token;
}
function scan(docs,global){
  const counts=new Map();
  for(const doc of docs){
    const seen=new Set(),nulls=new Set(),nonnull=new Set();
    function walk(node,wild,pos){
      if(wild.length>MAX_DEPTH||++global.nodes>MAX_NODES)fail();
      addPath(global.pos,global.pb,pos);
      const token=addPath(global.wild,global.wb,wild);
      if(!counts.has(token))counts.set(token,blank());
      const c=counts.get(token);c.occurrences++;c.types[node.kind]=(c.types[node.kind]||0)+1;
      seen.add(token);(node.kind==="null"?nulls:nonnull).add(token);
      if(node.kind==="object"){
        if(!node.value.size)c.empty_objects++;
        for(const [key,child] of node.value){
          global.payload+=validText(key,128);if(global.payload>MAX_BYTES)fail();
          walk(child,[...wild,["key",key]],[...pos,["key",key]]);
        }
      }else if(node.kind==="array"){
        if(!node.value.length)c.empty_arrays++;
        for(let i=0;i<node.value.length;i++)walk(node.value[i],[...wild,["any_index",true]],[...pos,["index",i]]);
      }else if(node.kind==="string"){
        global.payload+=validText(node.value,4096);if(global.payload>MAX_BYTES)fail();
      }
    }
    walk(doc,[],[]);
    for(const p of seen)counts.get(p).documents_present++;
    for(const p of nulls)counts.get(p).documents_with_null++;
    for(const p of nonnull)counts.get(p).documents_with_nonnull++;
  }
  return counts;
}
function snapshot(c,docs){return {...c,documents_absent:docs-c.documents_present};}
function rate(bn,bd,an,ad){
  if(!bd||!ad)return EMPTY;
  const delta=an*bd-bn*ad;return delta>0?"increased":delta<0?"decreased":"unchanged";
}
/** Lexical JSON text required to preserve integer versus real distinctions. */
export function compareJSON(text){
  const obj=parse(text);
  if(obj.kind!=="object"||obj.value.size!==3||!["before","after","mode"].every(k=>obj.value.has(k)))fail();
  const modeNode=obj.value.get("mode");
  if(modeNode.kind!=="string"||!["value","documents"].includes(modeNode.value))fail();
  const mode=modeNode.value,b=obj.value.get("before"),a=obj.value.get("after");
  if(mode==="documents"&&(b.kind!=="array"||a.kind!=="array"))fail();
  const bd=mode==="value"?[b]:b.value,ad=mode==="value"?[a]:a.value;
  if(bd.length>MAX_DOCS||ad.length>MAX_DOCS)fail();
  const g={nodes:0,payload:0,pos:new Map(),wild:new Map(),pb:{bytes:0},wb:{bytes:0}};
  addPath(g.pos,g.pb,[]);addPath(g.wild,g.wb,[]);
  const left=scan(bd,g),nb=g.nodes,right=scan(ad,g),na=g.nodes-nb;
  const comparable=!!(bd.length&&ad.length),paths=[];
  for(const path of [...g.wild.values()].sort(comparePath)){
    const token=JSON.stringify(segments(path)),before=snapshot(left.get(token)||blank(),bd.length),after=snapshot(right.get(token)||blank(),ad.length);
    const bt=Object.keys(before.types),at=Object.keys(after.types);
    const presence=!comparable?EMPTY:!before.documents_present?"introduced":!after.documents_present?"removed":"observed_on_both_sides";
    paths.push({path:segments(path),before,after,presence_change:presence,
      types_added:comparable?at.filter(x=>!bt.includes(x)).sort(cmp):[],types_removed:comparable?bt.filter(x=>!at.includes(x)).sort(cmp):[],
      absent_rate_change:rate(before.documents_absent,bd.length,after.documents_absent,ad.length),
      null_document_rate_change:rate(before.documents_with_null,bd.length,after.documents_with_null,ad.length),
      nonnull_document_rate_change:rate(before.documents_with_nonnull,bd.length,after.documents_with_nonnull,ad.length)});
  }
  const result={schema:"pocket-lattice-l15-js-wildcard-math-v1",observation_only:true,source_completeness_verified:false,array_identity_inferred:false,
    mode,documents_before:bd.length,documents_after:ad.length,nodes_before:nb,nodes_after:na,comparison_available:comparable,paths};
  const json=JSON.stringify(result);let asciiBytes=0;
  for(let i=0;i<json.length;i++)asciiBytes+=json.charCodeAt(i)>127?6:1;
  if(asciiBytes>MAX_OUTPUT)fail();
  return result;
}

