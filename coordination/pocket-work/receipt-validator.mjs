// Metadata shape validation only. No tool dispatch, authorization, or proof of claimed evidence.
export function validateReceipt(r,board){
 const errors=[];
 const keys=["task_id","team","status","base_sha","candidate_sha","artifact_paths","grade","checks","result_sha256","summary"];
 const isObj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
 const isHex=(x,n)=>typeof x==="string"&&new RegExp("^[a-f0-9]{"+n+"}$").test(x);
 if(!isObj(r)||Object.keys(r).sort().join("|")!==keys.sort().join("|"))return{valid:false,errors:["closed receipt schema required"]};
 if(!board.tasks.some(t=>t.id===r.task_id&&t.team===r.team))errors.push("unknown task/team");
 if(!isHex(r.base_sha,40))errors.push("base SHA required");
 if(!["candidate_ready","blocked","waiting_input","no_new_work"].includes(r.status))errors.push("invalid status");
 if(!["functional_execution","generated_artifact","reviewed_metadata","preservation_status","none"].includes(r.grade))errors.push("invalid grade");
 if(typeof r.summary!=="string"||r.summary.length<8||r.summary.length>600||/[\u0000-\u001f\u007f]/.test(r.summary))errors.push("bounded summary required");
 const pathsOK=Array.isArray(r.artifact_paths)&&r.artifact_paths.length<=32&&r.artifact_paths.every(x=>typeof x==="string"&&x.length<=200&&x.split("/").every(s=>/^[A-Za-z0-9_-][A-Za-z0-9_.-]*$/.test(s)&&s!=="."&&s!==".."))&&new Set(r.artifact_paths).size===r.artifact_paths.length;
 if(!pathsOK)errors.push("unique safe relative artifact paths required");
 const checksOK=isObj(r.checks)&&Object.keys(r.checks).sort().join("|")==="independent_reference|positive|refused|regression"&&["positive","refused","regression"].every(k=>Number.isSafeInteger(r.checks[k])&&r.checks[k]>=0&&r.checks[k]<=100000)&&typeof r.checks.independent_reference==="boolean";
 if(!checksOK)errors.push("invalid check counts/reference");
 if(r.status==="candidate_ready"){
  if(!isHex(r.candidate_sha,40)||!pathsOK||r.artifact_paths.length===0)errors.push("candidate commit and artifact required");
  if(!isHex(r.result_sha256,64))errors.push("result SHA256 required");
  if(r.grade==="none"||!checksOK||r.checks.positive<1||!r.checks.independent_reference)errors.push("actual independent positive evidence required");
  if(["functional_execution","generated_artifact"].includes(r.grade)&&(!checksOK||r.checks.refused<1))errors.push("functional candidate needs refusal control");
 }else{
  if(r.candidate_sha!==null&&!isHex(r.candidate_sha,40))errors.push("invalid optional candidate SHA");
  if(r.result_sha256!==null&&!isHex(r.result_sha256,64))errors.push("invalid optional result hash");
 }
 return{valid:errors.length===0,errors};
}
