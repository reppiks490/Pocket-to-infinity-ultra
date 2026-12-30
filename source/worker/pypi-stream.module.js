// Bounded streaming projection of reviewed PyPI /info and Simple Index fields; no network or generic URL.
class PyPIProjectionError extends Error {}
const PYPI_MAX_KEY_BYTES=2000000;
const PYPI_JSON_WS=" \t\r\n",PYPI_JSON_PUNCT="{}[],:";
const PYPI_NUMBER=/^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?$/;
function pypiFail(m="Invalid streamed JSON"){throw new PyPIProjectionError(m)}
function pypiSafeValue(v){
 if(typeof v==="number"&&!Number.isFinite(v))pypiFail("Nonfinite selected JSON value");
 if(typeof v==="string"&&/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/.test(v))pypiFail("Invalid selected Unicode");
 if(v&&typeof v==="object")for(const [k,x] of Object.entries(v)){pypiSafeValue(k);pypiSafeValue(x)}
}
class PyPIProjectedJSON{
 constructor(pick,maxRetained=2000000,maxDepth=64,topLevel=false){
  this.topLevel=topLevel;
  this.pick=new Set(pick);this.max=maxRetained;this.depth=maxDepth;
  this.stack=[];this.done=false;this.result=Object.create(null);this.seenInfo=false;
  this.collect=null;this.collectKey=null;this.retained=0;this.retainedBytes=0;
  this.lex=null;this.buf=[];this.keep=false;this.escape=false;this.hex=0;this.hexValue=0;this.highPending=false;this.keyBudget=0;this.keyToken=false;this.tokenBytes=0;this.selectedToken=false;
 }
 valueMode(){
  if(!this.stack.length)return this.topLevel?"info":"root";
  const f=this.stack.at(-1);
  if(!["value","value_or_end"].includes(f.phase))return null;
  if(f.mode==="root"&&f.key==="info")return "info";
  if(f.mode==="info"&&this.pick.has(f.key))return "selected";
  return f.mode==="selected"?"selected":"skip";
 }
 retainString(){
  const f=this.stack.at(-1);
  return this.collect!==null||this.valueMode()==="selected"||Boolean(f&&["key","key_or_end"].includes(f.phase)&&["root","info","selected"].includes(f.mode));
 }
 appendChar(c){if(this.keep){
  const cp=c.codePointAt(0),size=cp<128?1:cp<2048?2:cp<65536?3:4;this.tokenBytes+=size;
  let limit=Math.min(this.max,this.keyToken?393218:this.max);if(this.selectedToken)limit=Math.min(limit,this.max-this.retainedBytes);
  if(this.tokenBytes>limit)pypiFail("Selected token byte bound exceeded");this.buf.push(c)
 }}
 complete(){
  if(!this.stack.length){this.done=true;return}
  const f=this.stack.at(-1);
  if(!["value","value_or_end"].includes(f.phase))pypiFail();
  if(f.mode==="info"&&this.collect!==null){
   let v;try{v=JSON.parse(this.collect.join(""));pypiSafeValue(v)}catch{pypiFail("Invalid selected JSON value")}
   this.result[this.collectKey]=v;this.collect=null;this.collectKey=null;
  }
  f.phase="comma_or_end";
 }
 token(kind,raw){
  if(this.done)pypiFail("Trailing JSON data");
  const f=this.stack.at(-1),mode=this.valueMode();
  if(mode==="selected"&&this.collect===null){this.collect=[];this.collectKey=f.key}
  if(this.collect!==null){
   if(raw===null)pypiFail();if(kind==="atom"&&!["true","false","null"].includes(raw)){const n=Number(raw);if(!Number.isFinite(n)||Math.abs(n)>Number.MAX_SAFE_INTEGER||n===0&&/[1-9]/.test(raw.split(/[eE]/,1)[0]))pypiFail("Unsafe selected number")}this.retainedBytes+=kind==="string"?this.tokenBytes:raw.length;
   if(this.retainedBytes>this.max||this.collect.length>=200000)pypiFail("Selected metadata byte bound exceeded");
   this.collect.push(raw);this.retained+=raw.length;
  }
  if(f&&["key","key_or_end"].includes(f.phase)){
   if(kind==="}"&&f.phase==="key_or_end"){this.stack.pop();this.complete();return}
   if(kind!=="string")pypiFail("JSON object key required");
   if(f.mode!=="skip"){
    let k;try{k=JSON.parse(raw)}catch{pypiFail()}
    pypiSafeValue(k);const keyBytes=new TextEncoder().encode(k).byteLength;if(keyBytes>65536)pypiFail("JSON key exceeds bound");this.keyBudget+=keyBytes+64;if(this.keyBudget>PYPI_MAX_KEY_BYTES)pypiFail("Projected key memory budget exceeded");
    if(f.seen.has(k))pypiFail("Duplicate projected JSON key");
    f.seen.add(k);if(f.seen.size>100000)pypiFail("Projected key count exceeds bound");f.key=k;
   }
   f.phase="colon";return;
  }
  if(f&&f.phase==="colon"){if(kind!==":")pypiFail("JSON colon required");f.phase="value";return;}
  if(f&&f.phase==="comma_or_end"){
   if(kind===(f.type==="object"?"}":"]")){this.stack.pop();this.complete();return}
   if(kind!==",")pypiFail("JSON comma required");f.phase=f.type==="object"?"key":"value";return;
  }
  if(f&&f.phase==="value_or_end"&&kind==="]"){this.stack.pop();this.complete();return}
  if(mode===null)pypiFail();
  if(["root","info"].includes(mode)&&kind!=="{")pypiFail("Expected metadata object");
  if(mode==="info")this.seenInfo=true;
  if(kind==="{"||kind==="["){
   if(this.stack.length>=this.depth)pypiFail("JSON nesting exceeds bound");
   this.stack.push({type:kind==="{"?"object":"array",phase:kind==="{"?"key_or_end":"value_or_end",mode,seen:new Set()});return;
  }
  if(!["string","atom"].includes(kind))pypiFail("JSON value required");
  this.complete();
 }
 atom(){
  const raw=this.buf.join("");
  if(!["true","false","null"].includes(raw)&&!PYPI_NUMBER.test(raw))pypiFail("Invalid JSON atom");
  this.lex=null;this.buf=[];this.token("atom",raw);
 }
 feed(text){
  let i=0;const special=/["\\\x00-\x1f]/g;
  while(i<text.length){
   // Scan discarded ordinary spans in native regex, but keep all escape,
   // quote and raw control handling in the original lexer.
   if(this.lex==="string"&&!this.keep&&!this.escape&&!this.hex&&!this.highPending){
    special.lastIndex=i;const found=special.exec(text);if(found===null)return;i=found.index;
   }
   const cp=text.codePointAt(i),c=cp>65535?String.fromCodePoint(cp):text[i];i+=cp>65535?2:1;
   if(this.lex==="string"){
    this.appendChar(c);
    if(this.hex){
     if(!/^[0-9a-fA-F]$/.test(c))pypiFail("Invalid unicode escape");
     this.hexValue=this.hexValue*16+parseInt(c,16);this.hex--;
     if(!this.hex){const unit=this.hexValue;
      if(this.highPending){if(unit<0xDC00||unit>0xDFFF)pypiFail("Invalid Unicode surrogate pair");this.highPending=false}
      else if(unit>=0xD800&&unit<=0xDBFF)this.highPending=true;
      else if(unit>=0xDC00&&unit<=0xDFFF)pypiFail("Invalid Unicode surrogate pair");
     }
    }
    else if(this.escape){this.escape=false;if(c==="u"){this.hex=4;this.hexValue=0}else if(this.highPending)pypiFail("Invalid Unicode surrogate pair");else if(!'"\\/bfnrt'.includes(c))pypiFail("Invalid JSON escape")}
    else if(this.highPending&&c!=="\\")pypiFail("Invalid Unicode surrogate pair");
    else if(c==="\\")this.escape=true;
    else if(c==='"'){const raw=this.keep?this.buf.join(""):null;this.lex=null;this.buf=[];this.token("string",raw)}
    else if(c.charCodeAt(0)<32)pypiFail("Invalid JSON string character");
    continue;
   }
   if(this.lex==="atom"){
    if(!(PYPI_JSON_WS+PYPI_JSON_PUNCT).includes(c)){this.buf.push(c);if(this.buf.length>128)pypiFail("JSON atom exceeds bound");continue}
    this.atom();
   }
   if(PYPI_JSON_WS.includes(c))continue;
   if(PYPI_JSON_PUNCT.includes(c))this.token(c,c);
   else if(c==='"'){this.lex="string";this.keep=this.retainString();this.buf=[];this.escape=false;this.hex=0;this.hexValue=0;this.highPending=false;const f=this.stack.at(-1);this.keyToken=Boolean(this.keep&&f&&["key","key_or_end"].includes(f.phase));this.tokenBytes=0;this.selectedToken=this.collect!==null||this.valueMode()==="selected";this.appendChar(c)}
   else if("-0123456789tfn".includes(c)){this.lex="atom";this.buf=[c]}
   else pypiFail("Invalid JSON token");
  }
 }
 finish(){
  if(this.lex==="atom")this.atom();
  if(this.lex||!this.done||this.stack.length||!this.seenInfo||!Object.keys(this.result).length)pypiFail("Incomplete or missing PyPI metadata");
  if(new TextEncoder().encode(JSON.stringify(this.result)).byteLength>this.max)pypiFail("Projected output exceeds bound");
  return this.result;
 }
}
// Fixed FDA metadata projection: bounded list, selected flat and one nested subobject.
class FDAProjectedJSON extends PyPIProjectedJSON{
 constructor(pick,limit,maxRetained=2000000){
  if(!Number.isSafeInteger(limit)||limit<1||limit>5||!pick.length||pick.some(k=>k.split(".").length>2||k.includes(".")&&!k.startsWith("openfda.")))pypiFail("Invalid reviewed FDA projection");
  super(pick.filter(k=>!k.includes(".")),maxRetained);
  this.nested=new Set(pick.filter(k=>k.startsWith("openfda.")).map(k=>k.slice(8)));
  this.rows=[];this.limit=limit;this.seenRows=false;
 }
 valueMode(){
  if(!this.stack.length)return "root";
  const f=this.stack.at(-1);if(!["value","value_or_end"].includes(f.phase))return null;
  if(f.mode==="root"&&f.key==="results")return "rows";
  if(f.mode==="rows")return this.rows.length<this.limit?"info":"skip";
  if(f.mode==="info"&&f.key==="openfda"&&this.nested.size)return "openfda";
  if(f.mode==="openfda"&&this.nested.has(f.key))return "selected";
  if(f.mode==="root")return "skip";
  return super.valueMode();
 }
 retainString(){const f=this.stack.at(-1);return super.retainString()||Boolean(f&&f.mode==="openfda"&&["key","key_or_end"].includes(f.phase))}
 token(kind,raw){const mode=this.valueMode();if(mode==="rows"){if(kind!=="[")pypiFail("Expected FDA result array");this.seenRows=true;}if(mode==="openfda"&&kind!=="{")pypiFail("Expected FDA identification metadata object");super.token(kind,raw)}
 complete(){
  const f=this.stack.at(-1);
  if(f&&f.mode==="openfda"&&this.collect!==null){
   let v;try{v=JSON.parse(this.collect.join(""));pypiSafeValue(v)}catch{pypiFail("Invalid selected JSON value")}
   this.result.openfda??=Object.create(null);this.result.openfda[this.collectKey]=v;
   this.collect=null;this.collectKey=null;
  }
  if(f&&f.mode==="rows"&&this.rows.length<this.limit){if(!Object.keys(this.result).length)pypiFail("FDA record lacks reviewed metadata");this.rows.push(this.result);this.result=Object.create(null)}
  super.complete();
 }
 finish(){if(this.lex==="atom")this.atom();if(this.lex||!this.done||this.stack.length||!this.seenRows)pypiFail("Incomplete or missing FDA results");if(new TextEncoder().encode(JSON.stringify(this.rows)).byteLength>this.max)pypiFail("Projected FDA output exceeds bound");return this.rows}
}

// Reviewed abbreviated npm packument: version map keys only.
const NPM_VERSION_KEY=/^(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$/;
function npmIndexResult(data){
 if(!data||typeof data!=="object"||Array.isArray(data)||typeof data.name!=="string"||!data.name||data.name.length>180)pypiFail("Missing npm package identity");
 let versions=data.versions;const tags=data["dist-tags"];
 if(versions&&typeof versions==="object"&&!Array.isArray(versions)){if(Object.values(versions).some(v=>!v||typeof v!=="object"||Array.isArray(v)))pypiFail("Malformed npm version metadata");versions=Object.keys(versions)}
 if(!Array.isArray(versions)||!versions.length||versions.length>20000||versions.some(v=>typeof v!=="string"||v.length>180||!NPM_VERSION_KEY.test(v)))pypiFail("Invalid or excessive npm version index");
 const known=new Set(versions);if(known.size!==versions.length||!tags||typeof tags!=="object"||Array.isArray(tags)||Object.keys(tags).length>100||Object.entries(tags).some(([k,v])=>!k.length||k.length>180||typeof v!=="string"||!known.has(v)))pypiFail("Invalid npm tags or version keys");
 const result={name:data.name,"dist-tags":tags,versions:[...versions].sort()};
 if(Object.hasOwn(data,"modified")){if(typeof data.modified!=="string"||data.modified.length>80)pypiFail("Invalid npm modification stamp");result.modified=data.modified}
 return result;
}
class NPMProjectedJSON extends PyPIProjectedJSON{
 constructor(pick,maxRetained=2000000){
  if([...new Set(pick)].sort().join(",")!=="dist-tags,modified,name,versions")pypiFail("Invalid reviewed npm projection");
  super(pick.filter(k=>k!=="versions"),maxRetained,64,true);this.versions=[];this.seenVersions=false;
 }
 valueMode(){const f=this.stack.at(-1);if(f&&["value","value_or_end"].includes(f.phase)&&f.mode==="info"&&f.key==="versions")return "versions";return super.valueMode()}
 retainString(){const f=this.stack.at(-1);return super.retainString()||Boolean(f&&f.mode==="versions"&&["key","key_or_end"].includes(f.phase))}
 token(kind,raw){
  const f=this.stack.at(-1);if(this.valueMode()==="versions"){if(kind!=="{")pypiFail("Expected npm version map");this.seenVersions=true}
  if(f&&f.mode==="versions"){
   if(["key","key_or_end"].includes(f.phase)&&kind==="string"){let v;try{v=JSON.parse(raw)}catch{pypiFail("Invalid npm version key")}if(typeof v!=="string"||v.length>180||!NPM_VERSION_KEY.test(v)||this.versions.length>=20000)pypiFail("Invalid or excessive npm version index");this.versions.push(v)}
   else if(f.phase==="value"&&kind!=="{")pypiFail("Malformed npm version metadata");
  }
  super.token(kind,raw);
 }
 finish(){const base=super.finish();if(!this.seenVersions)pypiFail("Missing npm version map");const result=npmIndexResult({...base,versions:this.versions});if(new TextEncoder().encode(JSON.stringify(result)).byteLength>this.max)pypiFail("Projected npm output exceeds bound");return result}
}

async function consumeReviewedJSONBody(response,{deadline,maxBytes},consume){
 const decoder=new TextDecoder("utf-8",{fatal:true,ignoreBOM:true});
 if(!response.body)pypiFail("Missing response body");
 const reader=response.body.getReader();let total=0,success=false,expected=null;
 try{
  const length=response.headers.get("content-length"),transfer=response.headers.get("transfer-encoding"),encoding=(response.headers.get("content-encoding")??"identity").toLowerCase().trim();
  // Fetch delivers decoded content for recognized compression. No arbitrary
  // or stacked coding can be treated as verified JSON framing by this adapter.
  if(transfer!==null&&transfer.trim().toLowerCase()!=="chunked")pypiFail("Unsupported HTTP transfer encoding");
  if(!["identity","gzip","deflate","br","zstd"].includes(encoding))pypiFail("Unsupported HTTP content encoding");
  if(length!==null){
   if(transfer!==null||!/^[0-9]{1,16}$/.test(length)||!Number.isSafeInteger(Number(length)))pypiFail("Invalid stream framing");
   if(Number(length)>maxBytes)pypiFail("Stream transport bound exceeded");
   // Fetch may deliver decoded compressed content; raw Content-Length cannot
   // be compared to decoded bytes. Identity framing is compared exactly.
   if(encoding==="identity"||encoding==="")expected=Number(length);
  }
  while(true){
   if(Date.now()>deadline)pypiFail("Stream deadline exceeded");
   let readTimer;
   let next;
   try{next=await Promise.race([reader.read(),new Promise((_,reject)=>{readTimer=setTimeout(()=>reject(new PyPIProjectionError("Stream deadline exceeded")),Math.max(0,deadline-Date.now()))})]);}
   finally{clearTimeout(readTimer)}
   const {done,value}=next;if(done)break;
   total+=value.byteLength;if(total>maxBytes||expected!==null&&total>expected)pypiFail("Stream transport bound exceeded");
   // Bound temporary decoded strings and recheck time through oversized chunks.
   for(let offset=0;offset<value.byteLength;offset+=65536){
    if(Date.now()>deadline)pypiFail("Stream deadline exceeded");
    consume(decoder.decode(value.subarray(offset,offset+65536),{stream:true}));
   }
  }
  if(expected!==null&&total!==expected)pypiFail("Incomplete HTTP response body");
  consume(decoder.decode());if(Date.now()>deadline)pypiFail("Stream deadline exceeded");
  success=true;return total;
 }catch(e){if(e instanceof PyPIProjectionError)throw e;pypiFail("Invalid or interrupted HTTP response stream")}
 finally{if(!success)void reader.cancel().catch(()=>{});try{reader.releaseLock()}catch{}}
}

async function readReviewedRestJSON(response,deadline,maxBytes){
 const parts=[];await consumeReviewedJSONBody(response,{deadline,maxBytes},part=>parts.push(part));return parts.join("");
}
async function readPyPIInfo(response,pick,{deadline=Date.now()+25000,maxBytes=64*1024*1024,maxRetained=2000000,topLevel=false,listLimit=null,npmIndex=false}={}){
 const parser=npmIndex?new NPMProjectedJSON(pick,maxRetained):listLimit===null?new PyPIProjectedJSON(pick,maxRetained,64,topLevel):new FDAProjectedJSON(pick,listLimit,maxRetained);
 const bytes=await consumeReviewedJSONBody(response,{deadline,maxBytes},part=>parser.feed(part));
 const result=parser.finish();if(Date.now()>deadline)pypiFail("Stream deadline exceeded");return {result,metrics:{bytes,retained_chars:parser.retained}};
}
