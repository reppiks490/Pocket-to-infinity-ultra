// Fixed JSON Schemas for the host protocol. These are gateways, not route-count additions.
export const closed=(properties,required=Object.keys(properties))=>({type:'object',properties,required,additionalProperties:false})
export const exactID={type:'string',pattern:'^[a-z][a-z0-9_.-]{1,95}$',maxLength:96}
export const operation=closed({
 name:{type:'string',pattern:'^[a-z][a-z0-9_-]{0,31}$'},tool:exactID,
 args:{type:'object',description:'Bind a prior output with {"$ref":"name","pointer":"/result/field"}. Escape literal reference objects with $literal.'},
 expect:{type:'array',maxItems:24,items:closed({
  pointer:{type:'string',maxLength:512,pattern:'^/result(/|$)'},
  op:{type:'string',enum:['nonempty','exists','equals','near','range','length']},
  value:{},tolerance:{type:'number',minimum:0}
 },['pointer','op'])}
},['name','tool','args'])
export const workflowSchema=closed({
 steps:{type:'array',minItems:1,maxItems:32,items:operation},
 timeoutMs:{type:'integer',minimum:100,maximum:180000,default:90000},
 retries:{type:'integer',minimum:0,maximum:2,default:0,description:'Retry only transient launch failures before dispatch.'},
 idempotencyKey:{type:'string',pattern:'^[A-Za-z0-9_.:-]{1,96}$',description:'Optional five-minute key local to this server process.'}
},['steps'])
export const workflowMcp=[
 {name:'offline.workflow',description:'Preflight or execute one bounded workflow using offline tool IDs and explicit references. Plan checks shapes and permissions with zero dispatches.',inputSchema:closed({mode:{type:'string',enum:['plan','execute']},workflow:workflowSchema})},
 {name:'offline.verify_workflow',description:'Check a complete workflow response against its request and current component digests. This is an integrity check, not a proof of origin.',inputSchema:closed({workflow:workflowSchema,response:{type:'object'}})}
]
