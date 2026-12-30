// First-party bounded pure-data table algorithms. No filesystem, provider or executable dispatch.
function makeOperations() {
  const MAX_ROWS=1000,MAX_COLS=40,MAX_TEXT=400,MAX_NUMBER=1e12;
  const fail=m=>{throw new Error(m)};
  const need=(ok,m)=>{if(!ok)fail(m)};
  const scalar=v=>v===null||typeof v==="boolean"||(typeof v==="string"&&v.length<=MAX_TEXT)||(typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=MAX_NUMBER);
  const string=v=>typeof v==="string"&&v.length>0&&v.length<=MAX_TEXT&&v.trim()===v;
  const object=v=>v!==null&&typeof v==="object"&&!Array.isArray(v)&&Object.getPrototypeOf(v)===Object.prototype;
  const fields=(a,required,optional=[])=>{
    need(object(a),"Expected a JSON object");
    need(required.every(k=>Object.hasOwn(a,k))&&Object.keys(a).every(k=>required.includes(k)||optional.includes(k)),"Missing or unapproved fields");
  };
  const table=t=>{
    fields(t,["headers","rows"]);
    need(Array.isArray(t.headers)&&t.headers.length>0&&t.headers.length<=MAX_COLS&&t.headers.every(string)&&new Set(t.headers).size===t.headers.length,"Distinct nonblank column names required");
    need(Array.isArray(t.rows)&&t.rows.length<=MAX_ROWS&&t.rows.every(r=>Array.isArray(r)&&r.length===t.headers.length&&r.every(scalar)),"Invalid rectangular table or cell");
    return t;
  };
  const indexes=(t,names,allowEmpty=false)=>{
    need(Array.isArray(names)&&(allowEmpty||names.length>0)&&names.length<=MAX_COLS&&new Set(names).size===names.length&&names.every(x=>string(x)&&t.headers.includes(x)),"Unknown or repeated column");
    return names.map(x=>t.headers.indexOf(x));
  };
  const key=(row,cols)=>JSON.stringify(cols.map(i=>row[i]));
  const values=(row,cols)=>cols.map(i=>row[i]);
  const number=v=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=MAX_NUMBER;
  const sum=(xs)=>{let total=0,c=0;for(const x of xs){const y=x-c,t=total+y;c=(t-total)-y;total=t;}need(Number.isFinite(total)&&Math.abs(total)<=MAX_NUMBER*MAX_ROWS,"Numeric result out of bounds");return total;};
  const stats=xs=>{need(xs.every(x=>x===null||number(x)),"Numeric column must contain only numbers or null");const a=xs.filter(x=>x!==null),total=sum(a);return {count:a.length,missing:xs.length-a.length,sum:a.length?total:null,mean:a.length?total/a.length:null,min:a.length?Math.min(...a):null,max:a.length?Math.max(...a):null};};
  function parse(a){
    fields(a,["text","delimiter","types","null_tokens"]);
    need(typeof a.text==="string"&&a.text.length>0&&a.text.length<=100000,"Bounded text required");
    need([",",";","\t"].includes(a.delimiter),"Use comma, semicolon or tab");
    need(Array.isArray(a.types)&&a.types.length>0&&a.types.length<=MAX_COLS&&a.types.every(x=>["text","integer","number","boolean"].includes(x)),"Explicit column types required");
    need(Array.isArray(a.null_tokens)&&a.null_tokens.length<=8&&a.null_tokens.every(x=>typeof x==="string"&&x.length<=MAX_TEXT)&&new Set(a.null_tokens).size===a.null_tokens.length,"Distinct null tokens required");
    const s=a.text.startsWith("\uFEFF")?a.text.slice(1):a.text, rows=[];let row=[],value="",mode=0,ended=false;
    const push=()=>{need(value.length<=MAX_TEXT,"Cell too long");row.push(value);need(row.length<=MAX_COLS,"Too many columns");value="";mode=0;};
    const finish=()=>{push();rows.push(row);need(rows.length<=MAX_ROWS+1,"Too many rows");row=[];ended=true;};
    for(let i=0;i<s.length;i++){
      const ch=s[i];ended=false;
      if(mode===1){if(ch==='"'){if(s[i+1]==='"'){value+='"';i++;}else mode=2;}else value+=ch;continue;}
      if(ch===a.delimiter){push();continue;}
      if(ch==="\n"||ch==="\r"){if(ch==="\r"){need(s[i+1]==="\n","Use LF or CRLF record endings");i++;}finish();continue;}
      need(mode!==2,"Unexpected text after quoted field");
      if(ch==='"'){need(mode===0,"Quote inside unquoted field");mode=1;continue;}
      value+=ch;mode=3;
    }
    need(mode!==1,"Unterminated quoted field");
    if(!ended||row.length||value.length||mode!==0)finish();
    need(rows.length>=1,"Header required");
    const headers=rows.shift();
    need(headers.length===a.types.length,"Header and type width differ");
    const typed=rows.map(r=>{
      need(r.length===headers.length,"Ragged delimited row");
      return r.map((v,i)=>{
        if(a.null_tokens.includes(v))return null;
        const t=a.types[i];
        if(t==="text")return v;
        if(t==="boolean"){need(v==="true"||v==="false","Use true or false exactly");return v==="true";}
        need((t==="integer"?/^-?(?:0|[1-9]\d*)$/:/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?$/).test(v),"Invalid numeric cell");
        const n=Number(v);need(number(n)&&(t!=="integer"||Number.isSafeInteger(n))&&(n!==0||!/[1-9]/.test(v.split(/[eE]/)[0])),"Numeric cell out of bounds or underflow");return Object.is(n,-0)?0:n;
      });
    });
    const out={headers,rows:typed};table(out);return {table:out,row_count:typed.length,types:a.types};
  }
  function aggregate(a){
    fields(a,["table","group_by","measure"]);
    const t=table(a.table),g=indexes(t,a.group_by,true),m=indexes(t,[a.measure])[0],groups=new Map();
    for(const row of t.rows){const v=values(row,g),k=JSON.stringify(v);if(!groups.has(k))groups.set(k,{key:v,items:[]});groups.get(k).items.push(row[m]);}
    if(!g.length&&!groups.size)groups.set("[]",{key:[],items:[]});
    need(groups.size<=200,"Group limit exceeded");
    return {group_by:a.group_by,measure:a.measure,groups:[...groups.values()].map(g=>({key:g.key,rows:g.items.length,...stats(g.items)}))};
  }
  function pivot(a){
    fields(a,["table","row_by","column_by","measure"]);
    const t=table(a.table),ri=indexes(t,[a.row_by])[0],ci=indexes(t,[a.column_by])[0],mi=indexes(t,[a.measure])[0];
    need(new Set([ri,ci,mi]).size===3,"Distinct pivot columns required");
    const labels=new Map(),groups=new Map();
    for(const row of t.rows){
      const rk=JSON.stringify(row[ri]),ck=JSON.stringify(row[ci]);
      need(row[mi]===null||number(row[mi]),"Numeric measure required");
      if(!labels.has(ck))labels.set(ck,row[ci]);
      if(!groups.has(rk))groups.set(rk,{key:row[ri],cells:new Map()});
      const cells=groups.get(rk).cells;
      if(!cells.has(ck))cells.set(ck,[]);cells.get(ck).push(row[mi]);
    }
    need(labels.size<=30&&groups.size<=100,"Pivot dimensions exceeded");
    return {row_by:a.row_by,column_by:a.column_by,measure:a.measure,columns:[...labels.values()],rows:[...groups.values()].map(r=>{
      const cells=[...labels.keys()].map(k=>r.cells.has(k)?stats(r.cells.get(k)):null);
      return {key:r.key,values:cells.map(x=>x?.sum??null),counts:cells.map(x=>x?.count??0),observed_rows:cells.map((x,i)=>r.cells.get([...labels.keys()][i])?.length??0)};
    })};
  }
  function join(a){
    fields(a,["left","right","left_keys","right_keys"]);
    const l=table(a.left),r=table(a.right),lk=indexes(l,a.left_keys),rk=indexes(r,a.right_keys);
    need(lk.length===rk.length,"Key widths differ");
    const extra=r.headers.map((h,i)=>rk.includes(i)?null:i).filter(x=>x!==null);
    const headers=[...l.headers,...extra.map(i=>"right_"+r.headers[i])];need(headers.length<=MAX_COLS&&headers.every(string)&&new Set(headers).size===headers.length,"Output header collision or width");
    const map=new Map();
    for(const row of r.rows){need(values(row,rk).every(x=>x!==null),"Null join key");const k=key(row,rk);need(!map.has(k),"Right keys must be unique");map.set(k,row);}
    let unmatched=0;const rows=l.rows.map(row=>{need(values(row,lk).every(x=>x!==null),"Null join key");const match=map.get(key(row,lk));if(!match)unmatched++;return [...row,...extra.map(i=>match?match[i]:null)];});
    return {table:{headers,rows},matched:rows.length-unmatched,unmatched};
  }
  function profile(a){
    fields(a,["table"]);const t=table(a.table);
    return {rows:t.rows.length,columns:t.headers.map((name,i)=>{
      const vals=t.rows.map(r=>r[i]),non=vals.filter(v=>v!==null),types={string:0,number:0,boolean:0};
      for(const v of non)types[typeof v]++;
      return {name,nulls:vals.length-non.length,empty_strings:non.filter(x=>x==="").length,distinct_nonnull:new Set(non.map(v=>JSON.stringify(v))).size,types,numeric:types.number===non.length&&non.length?stats(vals):null};
    })};
  }
  function unpivot(a){
    fields(a,["table","retain","measure_columns"]);const t=table(a.table),retain=indexes(t,a.retain,true),measure=indexes(t,a.measure_columns);
    need(!retain.some(i=>measure.includes(i))&&retain.length+2<=MAX_COLS&&t.rows.length*measure.length<=MAX_ROWS,"Overlapping fields or output dimensions");
    const headers=[...a.retain,"variable","value"];need(new Set(headers).size===headers.length,"Output header collision");
    return {table:{headers,rows:t.rows.flatMap(row=>measure.map(i=>[...values(row,retain),t.headers[i],row[i]]))}};
  }
  const funcs=new Map([
    ["table.parse_delimited",parse],["table.group_summary",aggregate],["table.pivot_summary",pivot],
    ["table.join_exact",join],["table.profile",profile],["table.unpivot",unpivot]
  ]);
  return {names:[...funcs.keys()],call(name,args){need(funcs.has(name),"Unknown table route");return funcs.get(name)(args);}};
}
export const operations=makeOperations();
export { makeOperations };
