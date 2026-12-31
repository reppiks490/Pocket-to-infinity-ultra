// Literal table metadata only: no workbook, file, formula or execution.
export function headerPaths(input){
 const fail=()=>{throw Error("Invalid bounded header matrix")};
 if(!input||typeof input!=="object"||Array.isArray(input)||Object.keys(input).sort().join(",")!=="headers,policy")fail();
 const {headers,policy}=input;if(!["literal","carry_horizontal_missing"].includes(policy)||!Array.isArray(headers)||headers.length<1||headers.length>4||!Array.isArray(headers[0]))fail();
 const width=headers[0].length;if(width<1||width>64||headers.some(r=>!Array.isArray(r)||r.length!==width))fail();
 let count=0;for(const row of headers){for(const v of row){if(v===null)continue;if(typeof v!=="string"||Array.from(v).length>128||/[\u0000-\u001f\u007f-\u009f\ud800-\udfff]/u.test(v))fail();count+=Array.from(v).length;}}if(count>8192)fail();
 const effective=headers.map(row=>{let last=null;return row.map(v=>{if(v!==null){last=v;return v}return policy==="carry_horizontal_missing"?last:null})});
 return {policy,header_rows:headers.length,column_count:width,columns:Array.from({length:width},(_,i)=>({id:"col_"+String(i+1).padStart(3,"0"),raw:headers.map(r=>r[i]),effective:effective.map(r=>r[i])}))};
}
export function restoreHeaders(input){
 const fail=()=>{throw Error("Invalid header-column evidence")};
 if(!input||typeof input!=="object"||Array.isArray(input)||Object.keys(input).sort().join(",")!=="column_count,columns,header_rows,policy"||!Number.isSafeInteger(input.header_rows)||input.header_rows<1||input.header_rows>4||!Number.isSafeInteger(input.column_count)||input.column_count<1||input.column_count>64||!Array.isArray(input.columns)||input.columns.length!==input.column_count)fail();
 const n=input.header_rows;for(let i=0;i<input.columns.length;i++){const c=input.columns[i];if(!c||typeof c!=="object"||Array.isArray(c)||Object.keys(c).sort().join(",")!=="effective,id,raw"||c.id!=="col_"+String(i+1).padStart(3,"0")||!Array.isArray(c.raw)||c.raw.length!==n||!Array.isArray(c.effective)||c.effective.length!==n)fail()}
 const headers=Array.from({length:n},(_,j)=>input.columns.map(c=>c.raw[j]));const canonical=headerPaths({headers,policy:input.policy});
 for(let i=0;i<canonical.column_count;i++)for(let j=0;j<n;j++)if(canonical.columns[i].effective[j]!==input.columns[i].effective[j])fail();
 return {headers,policy:input.policy};
}
