// Evidence synthesis for independent study summaries, unless covariance is supplied.
// All effects and SEs use an additive scale. Convert ratios to logs before fitting.
import {kit,record,number,integer,real,count,boolean,choice,list,text,nullable,fileSchema,requireInput as need,sum} from '../schema.mjs'
import {square,Z,interval,dot,chi,student,normalTail,solve,tCut,weighted,varianceRoot,fit,factor,network} from '../synthesis.mjs'
import {plate,tip,circ,txt,path,line,range,fmt,ink,sub,light,color,points} from '../vector.mjs'

const label=text(56),effect=number(-1e5,1e5),se=number(1e-6,1e4)
const row={label,effect,se}
const spec=(n=2,extra={},max=120)=>({studies:list(record({...row,...extra}),n,max)})
const ci=list(real,2,2),unit=number(0,1),tau2=number(0,1e11)
const estimate={effect:real,se:real,ci95:ci}
const demo={studies:[.12,.55,.41,-.04,.21,.27,.45,.32,.2,.04,.23,.5].map((effect,i)=>({
 label:'Campus '+String.fromCharCode(65+i),effect,se:.06+(i*7%12)*.013
}))}
const design={
 reference:'Paper',
 studies:[
  {label:'East',from:'Paper',to:'App',effect:.5,se:.12},
  {label:'West',from:'App',to:'Tutor',effect:.1,se:.15},
  {label:'North',from:'Paper',to:'Tutor',effect:.43,se:.1},
  {label:'South',from:'Tutor',to:'Paper',effect:-.51,se:.11}
 ]
}
const networkInput={studies:list(record({...row,from:label,to:label}),2,120)}
function names({studies}){
 const ids=studies.map(r=>r.label)
 need(ids.every(s=>s.trim()===s)&&new Set(ids).size===ids.length,'Use distinct study labels without surrounding spaces')
 for(const r of studies){
  if('group' in r)need(r.group.trim()===r.group,'Use a nonblank trimmed group label')
  if('from' in r)need(r.from.trim()===r.from&&r.to.trim()===r.to&&r.from!==r.to,'Each contrast must name two distinct options without surrounding spaces')
 }
}
function estimate95(effect,se,cut=Z){return {effect,se,ci95:interval(effect,se,cut)}}
function paule({studies}){
 const df=studies.length-1,tau2=varianceRoot(studies,df)
 const {value,se,weights,q}=weighted(studies,tau2)
 // Modified Knapp-Hartung adjustment never narrows SE below the model-based value.
 const adjusted=se*Math.sqrt(Math.max(1,q/df))
 return {...estimate95(value,adjusted,tCut(df)),tau2,df,q,weights,
  prediction95:interval(value,Math.hypot(adjusted,Math.sqrt(tau2)),tCut(df-1))}
}
function profile({studies}){
 const df=studies.length-1,q=weighted(studies).q
 const lower=solve(x=>chi(x,df),.975,500),upper=solve(x=>chi(x,df),.025,500)
 // Q(0) below the lower cutoff implies an empty nonnegative confidence set.
 return {q,df,empty:q<lower,tau2Limits:q<lower?[]:[varianceRoot(studies,upper),varianceRoot(studies,lower)]}
}
function cumulative({studies}){
 let value=0,total=0,q=0
 return {steps:studies.map(({label,effect,se})=>{
  const weight=1/square(se),delta=effect-value
  const previous=total
  total+=weight
  value=previous<weight?effect-delta*(previous/total):value+delta*(weight/total)
  q+=weight*(previous/total)*square(delta)
  return {label,...estimate95(value,1/Math.sqrt(total)),q:Math.max(0,q)}
 })}
}
function subgroup({studies}){
 const groups=new Map()
 for(const r of studies){
  if(!groups.has(r.group))groups.set(r.group,[])
  groups.get(r.group).push(r)
 }
 need(groups.size>=2&&groups.size<studies.length,'Supply at least two groups and repeat a group')
 const {q,value:mean}=weighted(studies)
 const rows=Array.from(groups,([group,rs])=>{
  const {q,value,se}=weighted(rs)
  return {group,size:rs.length,...estimate95(value,se),q}
 })
 const between=sum(rows.map(r=>square((r.effect-mean)/r.se))),within=sum(rows.map(r=>r.q))
 const df=rows.length-1
 return {rows,q,within,between,df,p:chi(between,df)}
}
function moderator({studies,tau2}){
 const w=studies.map(r=>1/(square(r.se)+tau2))
 const {slope,intercept,q,df,slopeVar}=fit(studies.map(r=>r.moderator),studies.map(r=>r.effect),w)
 const se=Math.sqrt(slopeVar*Math.max(1,q/df))
 return {slope,intercept,se,ci95:interval(slope,se,tCut(df)),p:student(slope/se,df),q,df}
}
function egger({studies}){
 const {slope,intercept,q,df,interceptVar}=fit(studies.map(r=>1/r.se),studies.map(r=>r.effect/r.se),studies.map(()=>1))
 const se=Math.sqrt(q/df*interceptVar)
 const scale=Math.max(1,...studies.map(r=>Math.abs(r.effect/r.se)))
 need(Math.sqrt(q/df)>1e-12*scale,'No estimable residual variation for this asymmetry test')
 return {intercept,slope,se,ci95:interval(intercept,se,tCut(df)),p:student(intercept/se,df),df,
  interpretation:'Exploratory small-study effects test. Asymmetry alone cannot establish reporting bias.'}
}
function signFlip({studies,nullEffect}){
 const a=studies.map(r=>(r.effect-nullEffect)/square(r.se)),s=sum(a),tolerance=5e-14*sum(a.map(Math.abs))
 let extreme=0
 // Pair each configuration with its global sign reversal for a two-sided test.
 function countSigns(i,current){
  if(i===a.length){if(Math.abs(current)>=Math.abs(s)-tolerance)extreme+=2;return}
  countSigns(i+1,current+a[i]);countSigns(i+1,current-a[i])
 }
 countSigns(1,a[0])
 const permutations=2**a.length
 return {effect:weighted(studies).value,extreme,permutations,p:extreme/permutations}
}
// Sensitivity analysis under a stipulated two-class reporting model.
// A favorable, significant finding is assumed r times as likely to appear.
function selection({studies,direction,ratios,target}){
 need(ratios[0]===1&&ratios.every((r,i)=>i===0||r>ratios[i-1]),'Start with 1 and supply increasing reporting ratios')
 const sign=direction==='positive'?1:-1
 const favored=[],other=[]
 for(const row of studies)(sign*row.effect>=Z*row.se?favored:other).push(row)
 need(favored.length&&other.length,'Both favored and other findings are needed for a comparison')
 const a=weighted(favored),b=weighted(other)
 const wa=1/square(a.se),wb=1/square(b.se)
 const scenarios=ratios.map(ratio=>{
  const fa=wa/(wa+ratio*wb),fb=ratio*wb/(wa+ratio*wb)
  const effect=fa*a.value+fb*b.value
  const effectiveStudies=1/(square(fa)*sum(a.weights.map(square))+square(fb)*sum(b.weights.map(square)))
  return {ratio,effect,effectiveStudies}
 })
 const root=(target-a.value)*wa/((b.value-target)*wb)
 const last=ratios.at(-1)
 const tippingRatio=root>=1-1e-12&&root<=last*(1+1e-12)?Math.max(1,Math.min(last,root)):null
 return {favored:favored.map(s=>s.label),scenarios,tippingRatio,
  interpretation:'Hypothetical inverse selection weighting. Null tipping ratio means no unique crossing in the stated range.'}
}
function funnel({studies}){
 const {value}=weighted(studies)
 const top=Math.max(...studies.map(r=>r.se))*1.08
 const span=Math.max(2.1*top,...studies.map(r=>Math.abs(r.effect-value)*1.08))
 const x=range(value-span,value+span,135,994),y=range(0,top,188,570)
 const bounds=[[x(value),y(0)],[x(value+Z*top),y(top)],[x(value-Z*top),y(top)]]
 let art=path(points(bounds)+'Z',light(0))+line(x(value),188,x(value),570,color(0),2,'5 4')
 for(let i=0;i<=4;i++){
  const v=top*i/4
  art+=line(135,y(v),994,y(v),sub,.45)+txt(122,y(v)+5,fmt(v),14,sub,'end')
  art+=txt(135+859*i/4,600,fmt(value+(i/2-1)*span),15,sub,'middle')
 }
 art+=txt(135,165,'Standard error',16,ink)+txt(565,632,'Effect estimate',16,ink,'middle')
 const outside=[]
 for(const r of studies){
  const flag=Math.abs(r.effect-value)>Z*r.se
  if(flag)outside.push(r.label)
  art+=tip(r.label+' · '+fmt(r.effect)+' ± '+fmt(r.se)+' SE',circ(x(r.effect),y(r.se),7,color(flag?1:0),' stroke="white" stroke-width="1.5"'))
 }
 return {center:value,outside,file:plate('funnel','Study precision and effect','Evidence synthesis',
  'Fixed center '+fmt(value)+'   ·   '+outside.length+' outside 95% limits (orange)   ·   Exploratory, not a bias diagnosis',art,studies.length).file}
}
// 2×2 cells a,b are successes and failures for the first option, c,d for the second.
// Mantel–Haenszel common odds ratio with Robins–Breslow–Greenland log variance.
function mh({studies}){
 let R=0,S=0,PR=0,PSQR=0,QS=0
 for(const {a,b,c,d} of studies){
  const N=a+b+c+d
  need(Math.min(a+b,c+d,a+c,b+d)>0,'Each stratum must have two groups and both outcomes')
  const r=a*d/N,s=b*c/N,p=(a+d)/N,q=(b+c)/N
  R+=r;S+=s;PR+=p*r;PSQR+=p*s+q*r;QS+=q*s
 }
 need(R>0&&S>0,'Common odds ratio has a zero numerator or denominator')
 const oddsRatio=R/S,logSE=Math.sqrt((PR/square(R)+PSQR/(R*S)+QS/square(S))/2)
 return {oddsRatio,logSE,ci95:interval(Math.log(oddsRatio),logSE).map(Math.exp)}
}
function correlations({studies}){
 const rows=studies.map(r=>({effect:Math.atanh(r.r),se:1/Math.sqrt(r.n-3)}))
 const {value,se,q}=weighted(rows)
 return {r:Math.tanh(value),ci95:interval(value,se).map(Math.tanh),q,df:rows.length-1,p:chi(q,rows.length-1)}
}
function split({studies,from,to}){
 need(from!==to,'Compare two different named options')
 const direct=[],rest=[]
 for(const r of studies){
  if(r.from===from&&r.to===to)direct.push(r)
  else if(r.to===from&&r.from===to)direct.push({...r,effect:-r.effect})
  else rest.push(r)
 }
 need(direct.length&&rest.length>=2&&rest.some(r=>r.to===to||r.from===to),'Need both direct and indirect evidence')
 const m=weighted(direct)
 const contrast=network(rest,from).comparisons.find(r=>r.from===from&&r.to===to)
 need(contrast,'No connected indirect comparison')
 const difference=m.value-contrast.effect,se=Math.hypot(m.se,contrast.se)
 return {direct:m.value,indirect:contrast.effect,difference,se,ci95:interval(difference,se),p:chi(square(difference/se),1)}
}
function correlated({studies,correlation}){
 const n=studies.length
 need(correlation.length===n&&correlation.every(r=>r.length===n),'Use a square correlation matrix in study order')
 const V=correlation.map((r,i)=>r.map((v,j)=>{
  need(v===correlation[j][i]&&(i!==j||v===1),'Require exact symmetry and diagonal ones')
  return v*studies[i].se*studies[j].se
 }))
 const solve=factor(V),a=solve(studies.map(()=>1)),total=sum(a)
 need(total>0,'Precision must be positive')
 const weights=a.map(v=>v/total),value=dot(weights,studies.map(r=>r.effect))
 const e=studies.map(r=>r.effect-value),q=dot(e,solve(e))
 return {...estimate95(value,1/Math.sqrt(total)),weights,q,p:chi(q,n-1),df:n-1}
}
function intervals({studies,scale}){
 const transform=scale==='ratio'?Math.log:x=>x
 const rows=studies.map(({label,low,high})=>{
  need(low<high&&(scale!=='ratio'||low>0),'Use increasing 95% bounds, positive on the ratio scale')
  const a=transform(low),b=transform(high),se=(b-a)/(2*Z)
  need(se>=1e-6&&se<=1e4&&Math.abs(a+b)<=2e5,'Rescale estimates to keep SE in [0.000001, 10000]')
  return {label,effect:(a+b)/2,se}
 })
 return {studies:rows,scale:scale==='ratio'?'log':'additive'}
}
function shrink({studies,priorMean,priorSE,tau2,threshold}){
 const {value,se}=weighted(studies,tau2)
 const a=square(priorSE)/(square(priorSE)+square(se))
 const mu=a*value+(1-a)*priorMean,sd=Math.sqrt(a)*se
 const predictiveSD=Math.hypot(sd,Math.sqrt(tau2))
 const z=(threshold-mu)/predictiveSD
 const estimates=studies.map(({label,effect,se})=>{
  const b=tau2/(tau2+square(se))
  const posteriorMean=b*effect+(1-b)*mu
  const posteriorSD=Math.hypot(Math.sqrt(b)*se,(1-b)*sd)
  return {label,posteriorMean,posteriorSD}
 })
 return {mu,sd,credible95:interval(mu,sd),predictive95:interval(mu,predictiveSD),
  probabilityAbove:z>=0?normalTail(z):1-normalTail(z),estimates}
}
// Guard against internally inconsistent results even if the JSON shape is valid.
function verified(id,r,args){
 const within=(a,b)=>Math.abs(a-b)<=1e-7*Math.max(1,Math.abs(a),Math.abs(b))
 const encloses=([lo,hi],x)=>Number.isFinite(x)&&lo<=x&&x<=hi
 const n=args.studies.length
 if(r.weights&&(!within(sum(r.weights),1)||r.weights.length!==n))return false
 if('se' in r&&!(r.se>0))return false
 if('q' in r&&r.q<0)return false
 if(r.ci95&&!encloses(r.ci95,r.effect??r.difference??r.oddsRatio??r.r??r[id==='egger'?'intercept':'slope']))return false
 switch(id){
  case 'paule_mandel':
   return r.tau2>=0&&encloses(r.prediction95,r.effect)&&
    (r.tau2===0?r.q<=r.df:within(r.q,r.df))
  case 'q_profile':
   return r.empty?r.tau2Limits.length===0:r.tau2Limits.length===2&&r.tau2Limits[0]>=0&&r.tau2Limits[1]>=r.tau2Limits[0]
  case 'cumulative':
   return r.steps.length===n&&r.steps.every((s,i)=>s.label===args.studies[i].label&&encloses(s.ci95,s.effect)&&(!i||s.q>=r.steps[i-1].q))
  case 'subgroup':
   return within(r.q,r.between+r.within)&&sum(r.rows.map(g=>g.size))===n
  case 'sign_flip':
   return r.extreme>=2&&r.extreme<=r.permutations&&r.permutations===2**n
  case 'selection':
   return r.scenarios.length===args.ratios.length&&r.scenarios.every(s=>s.effectiveStudies>=1-1e-8&&s.effectiveStudies<=n+1e-8)
  case 'network':{
   const k=new Set(args.studies.flatMap(s=>[s.from,s.to])).size
   return r.comparisons.length===k*(k-1)/2&&r.df===n-k+1&&r.comparisons.every(c=>c.se>0&&encloses(c.ci95,c.effect))
  }
  case 'shrinkage':
   return r.estimates.length===n&&encloses(r.credible95,r.mu)&&encloses(r.predictive95,r.mu)
  default:return true
 }
}
export function register(add){
 const op=kit(add,'synthesis','Pocket • Evidence synthesis')
 function bind(id,title,input,output,demo,run,description){
  op(id,title,input,output,demo,run,{validate:names,verify:(r,args)=>verified(id,r,args),description:description||title,tags:['research','meta-analysis']})
 }
 const steps=record({label,...estimate,q:real})
 bind('paule_mandel','Estimate between-study variance and predict a new true effect',spec(3),
  {...estimate,tau2:real,q:real,df:count,weights:list(unit,3,120),prediction95:ci},demo,paule,
  'Paule–Mandel random effects with modified Knapp–Hartung 95% CI and approximate t(k−2) prediction interval. Independent additive effects, known SEs.')
 bind('q_profile','Invert Cochran Q for 95% heterogeneity variance limits',spec(),
  {q:real,df:count,empty:boolean,tau2Limits:list(real,0,2)},demo,profile,
  'Q-profile confidence set for tau squared under normal independent effects and known SEs. Empty means no nonnegative value passed the two-sided test.')
 bind('cumulative','Trace fixed-effect precision and heterogeneity in input order',spec(),
  {steps:list(steps,2,120)},demo,cumulative,'Cumulative fixed effects with nominal 95% intervals. Descriptive only, without sequential stopping adjustment.')
 bind('subgroup','Partition heterogeneity within and between study groups',spec(3,{group:label}),
  {rows:list(record({group:label,size:count,...estimate,q:real}),2,119),q:real,within:real,between:real,df:count,p:unit},
  {studies:demo.studies.map((r,i)=>({...r,group:i<6?'Print':'Audio'}))},subgroup,
  'Fixed-effect subgroup estimates with the between-group Q test. Groups must be independent. Differences are observational.')
 bind('moderator','Fit weighted meta-regression against a continuous moderator',{...spec(3,{moderator:effect}),tau2},
  {slope:real,intercept:real,se:real,ci95:ci,p:unit,q:real,df:count},
  {studies:demo.studies.map((r,i)=>({...r,moderator:i+1})),tau2:.01},moderator,
  'Estimate a moderator slope at supplied tau squared with modified Knapp–Hartung uncertainty. The interval and p-value apply to the slope.')
 bind('egger','Test small-study asymmetry with Egger regression',spec(10),
  {intercept:real,slope:real,se:real,ci95:ci,p:unit,df:count,interpretation:text(220)},demo,egger,
  'Egger intercept test using standardized estimates regressed on precision. Requires 10 or more independent estimates. Asymmetry has many causes.')
 bind('sign_flip','Enumerate exact two-sided sign flips of weighted deviations',{...spec(2,{},20),nullEffect:effect},
  {effect:real,extreme:count,permutations:count,p:unit},{...demo,nullEffect:0},signFlip,
  'Exact fixed-weight test for independent effects symmetric around a specified null. Up to 20 studies. Numerical ties included.')
 bind('selection','Find a reporting-bias tipping point for a pooled effect',
  {...spec(),direction:choice('positive','negative'),ratios:list(number(1,1e6),2,40),target:effect},
  {favored:list(label,1,119),scenarios:list(record({ratio:real,effect:real,effectiveStudies:real}),2,40),
   tippingRatio:nullable(real),interpretation:text(200)},
  {...demo,direction:'positive',ratios:[1,2,4,8,16],target:.15},selection,
  'Sensitivity to preferential reporting of significant two-sided 5% findings in the favored direction. Ratios start at one. Hypothetical model, not evidence of bias.')
 bind('funnel','Draw a funnel plot and flag estimates outside 95% limits',spec(3),
  {center:real,outside:list(label,0,120),file:fileSchema},demo,funnel,
  'Plot effects against standard errors around the common-effect center. Outliers do not establish bias.')
 const cell=integer(0,1e7)
 bind('mantel_haenszel','Pool stratified 2×2 tables with Mantel–Haenszel odds',
  {studies:list(record({label,a:cell,b:cell,c:cell,d:cell}),2,120)},
  {oddsRatio:real,logSE:real,ci95:ci},
  {studies:[{label:'Morning',a:14,b:9,c:8,d:13},{label:'Evening',a:20,b:4,c:16,d:8}]},mh,
  'Common odds ratio with Robins–Breslow–Greenland variance. Supply successes and failures as a,b for option one and c,d for option two per independent stratum.')
 bind('correlations','Pool independent correlations on the Fisher z scale',
  {studies:list(record({label,r:number(-.999999,.999999),n:integer(4,1e7)}),2,120)},
  {r:real,ci95:ci,q:real,df:count,p:unit},
  {studies:[{label:'A',r:.2,n:55},{label:'B',r:.42,n:80}]},correlations,
  'Fixed-effect Fisher z pooling with n−3 weights. Heterogeneity test on the z scale, 95% confidence limits on the correlation scale.')
 bind('network','Resolve all pairwise contrasts across a comparison network',{...networkInput,reference:label},
  {comparisons:list(record({from:label,to:label,...estimate}),1,190),q:real,df:count,p:nullable(unit)},design,
  ({studies,reference})=>network(studies,reference),
  'Common-effect network meta-analysis with independent two-option studies. Effects are to minus from. Up to 20 connected options. Residual Q p-value is null for a tree.')
 bind('node_split','Compare direct evidence against an independent indirect path',{...networkInput,from:label,to:label},
  {direct:real,indirect:real,difference:real,se:real,ci95:ci,p:unit},{studies:design.studies,from:'Paper',to:'Tutor'},split,
  'Remove all direct edges and refit the remaining connected network. Compare direct minus indirect effects by two-sided z test. Independent contrasts on the to minus from scale.')
 bind('correlated','Combine dependent estimates by generalized least squares',
  {...spec(2,{},32),correlation:list(list(number(-1,1),2,32),2,32)},
  {...estimate,weights:list(real,2,32),q:real,p:unit,df:count},
  {studies:demo.studies.slice(0,3),correlation:[[1,.4,.1],[.4,1,.2],[.1,.2,1]]},correlated,
  'Fit a common effect with known positive definite sampling correlation in study order. GLS weights may be negative.')
 bind('from_intervals','Recover study effects and SEs from published 95% intervals',
  {studies:list(record({label,low:effect,high:effect}),2,120),scale:choice('additive','ratio')},
  {studies:list(record(row),2,120),scale:choice('log','additive')},
  {studies:[{label:'North',low:.83,high:1.22},{label:'South',low:1.1,high:1.9}],scale:'ratio'},intervals,
  'Assumes normal 95% intervals symmetric on the chosen scale. Returns additive or log effects for downstream synthesis. Unsuitable for asymmetric or t intervals.')
 bind('shrinkage','Shrink noisy study effects and predict threshold exceedance',
  {...spec(),priorMean:effect,priorSE:se,tau2,threshold:effect},
  {mu:real,sd:real,credible95:ci,predictive95:ci,probabilityAbove:unit,estimates:list(record({label,posteriorMean:real,posteriorSD:real}),2,120)},
  {...demo,priorMean:0,priorSE:.2,tau2:.01,threshold:.05},shrink,
  'Normal hierarchical model with specified between-study variance and normal prior on the overall mean. Predicts a new true effect, conditional on tau squared.')
}
