import {kit,record,number,integer,real,count,boolean,text,list,nullable,choice} from '../schema.mjs'
import {link,clusters,survivorship,merge,columns,drift,keys,agreement,adjudicate,thresholds,batches,masks,splits,scorecard,evidence} from '../reconcile-core.mjs'

const cell=text(100,0),key=text(100),row=list(cell,1,8)
const rows=(max=500,min=1)=>list(row,min,max)
const indices=list(count,0,1024),weights=list(number(.001,1000),1,8)
const threshold=number(.000001,1),numbers=list(real,1,1024)
const assignments={
 matches:list(record({left:count,right:count,score:real,fields:numbers,review:boolean}),0,100),
 totalScore:real,unmatchedLeft:indices,unmatchedRight:indices
}
const event=record({threshold:nullable(real),cost:real,truePositives:count,trueNegatives:count,falsePositives:count,falseNegatives:count})
const snapshot=list(list(cell,2,8),0,250)
const targetRow=nullable(list(cell,2,8))
const linkExample={left:[['Blue Mill','PC1'],['Green Shop','PC2']],right:[['Green Shops','PC2'],['Blue Mills','PC1']],weights:[3,1],threshold:.75}
const rating=nullable(boolean)
export function register(add){
 const create=kit(add,'reconcile','Pocket • Data reconciliation')
 const op=(id,title,input,output,example,run,description,verify)=>create(id,title,input,output,example,run,{
  tags:['data','reconciliation','table'],description:description+' All row and column indices start at zero.',verify
 })
 op('link','Match two lists one to one with field scores',
  {left:rows(100),right:rows(100),weights,threshold},assignments,linkExample,link,
  'Compare corresponding string columns after Unicode normalization, Latin accent removal, common punctuation cleanup and lowercasing. Blank comparisons score zero. Maximize the sum of normalized edit similarities at or above threshold using a global assignment. Review flags mark eligible rivals within 0.05 of the selected score or better. Scores measure similarity, rounded to 12 decimal places.',
  (v,a)=>v.matches.length+v.unmatchedLeft.length===a.left.length&&v.matches.length+v.unmatchedRight.length===a.right.length&&v.matches.every(x=>x.score>=a.threshold)&&['left','right'].every(key=>new Set(v.matches.map(x=>x[key])).size===v.matches.length))
 op('clusters','Find duplicate records without weak transitive links',
  {rows:rows(100,2),weights,threshold},
  {groups:list(record({members:indices,weakest:real}),0,50),singletons:indices},
  {rows:[['North Works','5'],['North Work','5'],['South Works','7'],['North Works ','5']],weights:[3,1],threshold:.9},clusters,
  'Use complete-link hierarchical clustering with weighted normalized edit similarity. Blank columns contribute zero. Every pair within a group meets the threshold after rounding to 12 decimals. Input order breaks ties.',
  (v,a)=>v.groups.every(g=>g.weakest>=a.threshold)&&v.groups.flatMap(g=>g.members).length+v.singletons.length===a.rows.length)
 op('survivorship','Consolidate conflicting records with source evidence',
  {rows:rows(100,2),trust:list(integer(1,1000),2,100)},
  {values:list(nullable(cell)),support:numbers,provenance:list(indices),ties:indices},
  {rows:[['Blue Mill','CA','Tier 1'],['Blue Mill','','Tier 2'],['Blue Mills','CA','Tier 2']],trust:[3,2,1]},survivorship,
  'Combine rows already known to represent one entity. Each column uses a trust-weighted vote of nonblank trimmed values. Return source row numbers and winning support. Tied columns and wholly blank columns remain null.')
 op('merge','Reconcile independent edits with a common base table',
  {base:snapshot,left:snapshot,right:snapshot},
  {merged:list(list(cell,2,8),0,750),deleted:list(key,0,250),conflicts:list(record({key,reason:choice('delete-edit','new-key','cell'),columns:indices,base:targetRow,left:targetRow,right:targetRow}),0,500)},
  {base:[['P1','red','6'],['P2','blue','5']],left:[['P1','pink','6']],right:[['P1','red','8'],['P2','blue','4']]},merge,
  'Use the unique first string column as an exact key. Apply compatible cell edits to a new table. Return all versions of unresolved concurrent additions, edits or deletion conflicts separately.')
 op('columns','Map renamed columns using headers and observed values',
  {leftHeaders:list(key,1,8),rightHeaders:list(key,1,8),left:rows(),right:rows(),threshold},assignments,
  {leftHeaders:['Store name','Region'],rightHeaders:['Area','Store'],left:[['East','NY'],['West','WA']],right:[['NY','East'],['WA','West']],threshold:.5},columns,
  'Find the optimal one-to-one column map. Fields report normalized header similarity and Jaccard overlap of distinct nonblank folded values. Weight names at 40 percent and overlap at 60 percent. Empty pairs use names alone. Scores round to 12 decimals. Review flags mark rivals within 0.05 or better.')
 op('drift','Measure categorical drift between two table snapshots',
  {before:rows(),after:rows()},
  {columns:list(record({column:count,divergence:real,totalVariation:real,added:count,lost:count,largest:list(record({value:cell,before:real,after:real}),0,5)}))},
  {before:[['A','open'],['B','open'],['A','done']],after:[['C','open'],['A','done'],['C','done']]},drift,
  'For aligned string columns, compare empirical distributions with Jensen-Shannon divergence in bits and total variation. List new and lost category counts and the five largest changes in share. Empty strings count as a distinct category.')
 op('dependency_keys','Discover all minimal composite identifiers in a table',
  {rows:rows(500,2)},{keys:list(indices,0,70),excluded:indices},
  {rows:[['North','A',''],['North','B','x'],['South','A','x']]},keys,
  'Search every nonempty column combination for irreducible unique keys. Exclude columns with empty or whitespace-only cells. Uniqueness holds only for these observed rows.')
 op('agreement','Audit nominal agreement with missing ratings',
  {ratings:list(list(nullable(text(60)),2,24),2,500)},
  {alpha:real,observedDisagreement:real,expectedDisagreement:real,comparable:count,disputes:list(record({item:count,disagreement:real}),0,500)},
  {ratings:[['yes',null,'yes'],['no','yes','no'],['no','no','no'],[null,null,'yes']]},agreement,
  'Compute nominal Krippendorff alpha and rank disputed items by pairwise disagreement. Each row is an item. Use null for missing ratings. Items with fewer than two ratings are excluded.')
 op('adjudicate','Prioritize review of disputed binary labels',
  {ratings:list(list(rating,2,24),2,500),known:list(rating,2,500)},
  {probabilities:numbers,raters:list(record({sensitivity:real,specificity:real})),review:indices,converged:boolean,iterations:count},
  {ratings:[[true,true,false],[false,false,true],[true,null,false],[true,false,true]],known:[true,false,null,null]},adjudicate,
  'Fit a binary Dawid–Skene model using fixed reference labels from both classes. Use null for missing votes or unknown reference labels. Report estimated positive probabilities and most uncertain items first. Assumes independent raters, Beta(3,2) performance priors and Beta(2,2) prevalence. Inspect convergence and review manually.')
 op('thresholds','Choose a linkage cutoff from labeled pairs and error costs',
  {samples:list(record({score:number(0,1),matched:boolean}),2,1000),falsePositiveCost:integer(1,1000000),falseNegativeCost:integer(1,1000000)},
  {best:event,curve:list(event,2,1001)},
  {samples:[{score:.91,matched:true},{score:.82,matched:false},{score:.76,matched:true},{score:.41,matched:false}],falsePositiveCost:4,falseNegativeCost:1},thresholds,
  'Evaluate every distinct inclusive pairwise score cutoff. A null threshold rejects all. Prefer stricter cutoffs on equal costs. Use a separate validation sample before adoption. The estimate excludes competition for one-to-one assignments.')
 op('batches','Explain a deposit as a subset of ledger entries',
  {amounts:list(integer(1,100000000),1,100),target:integer(1,100000)},
  {solutions:text(40),ambiguous:boolean,witness:indices,subtotal:count,shortfall:count},
  {amounts:[500,125,200,300,175],target:675},batches,
  'Use positive integer minor units. Count exact subsets of distinct rows with arbitrary precision and show one witness. If none match, find the largest attainable subtotal below the target.',
  (v,a)=>v.witness.reduce((s,i)=>s+a.amounts[i],0)===v.subtotal&&v.subtotal+v.shortfall===a.target&&new Set(v.witness).size===v.witness.length)
 op('masks','Select columns to suppress for a minimum group size',
  {rows:rows(500,2),weights:list(integer(1,1000),1,8),k:integer(2,500)},
  {keep:indices,utility:count,minimum:count,groups:count,suppressed:indices,rows:list(list(nullable(cell),1,8),2,500)},
  {rows:[['A','red','001'],['A','red','002'],['B','blue','003'],['B','blue','004']],weights:[4,1,2],k:2},masks,
  'For selected quasi-identifiers, maximize retained column weight while every visible tuple occurs at least k times. Suppressed cells become null. Group size alone does not guarantee privacy or make the underlying data safe to share.',
  (v,a)=>v.minimum>=a.k&&v.rows.length===a.rows.length)
 op('splits','Build validation folds without shared identifiers',
  {rows:rows(500,2),folds:integer(2,20)},
  {assignment:indices,sizes:indices,components:list(indices,2,500)},
  {rows:[['A',''],['A','east'],['B','east'],['C','south'],['','west'],['D','west']],folds:3},splits,
  'Pass only grouping columns. Equal trimmed nonblank identifiers in a given column connect rows, including transitive links. Assign whole components largest-first to the lightest fold. This greedy size balance does not stratify labels.',
  (v,a)=>v.sizes.length===a.folds&&v.sizes.every(n=>n>0)&&v.components.every(g=>g.every(i=>v.assignment[i]===v.assignment[g[0]])))
 op('scorecard','Audit duplicate clusters against reviewed groups',
  {reference:list(key,2,500),predicted:list(key,2,500)},
  {adjustedRand:real,bcubedPrecision:real,bcubedRecall:real,bcubedF1:real,falseMerges:count,falseSplits:count,correctPairs:count,splitLabels:list(key,0,500),mergedLabels:list(key,0,500)},
  {reference:['A','A','B','C','C'],predicted:['1','1','1','2','3']},scorecard,
  'Compare aligned cluster labels regardless of naming. Report pair errors, affected labels, adjusted Rand and per-record B-cubed precision, recall and F1. Equivalent all-singleton or single-group partitions score one.')
 const comparisons=list(list(rating,1,20),1,500)
 op('evidence','Estimate field evidence from labeled record pairs',
  {matches:comparisons,nonmatches:comparisons,pairs:comparisons,prior:number(.000001,.999999)},
  {model:list(record({matchRate:real,nonmatchRate:real,agreeBits:real,disagreeBits:real}),1,20),scored:list(record({contributions:numbers,weight:real,posterior:real}),1,500)},
  {matches:[[true,true],[true,false],[true,null]],nonmatches:[[false,false],[false,true],[false,false]],pairs:[[true,true],[false,null]],prior:.08},evidence,
  'Fit Fellegi–Sunter agreement likelihoods with add-one smoothing. Each cell is true for agreement, false for disagreement or null for no evidence. Report log likelihood ratios in bits and a model probability with the supplied prior. Correlated fields can overstate evidence.')
}
