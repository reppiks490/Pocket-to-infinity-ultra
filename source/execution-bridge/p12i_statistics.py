"""Independent proportion comparisons and survey planning, supplied counts only."""
import math
from pocket_executor import Refused,fields,canonical
from p12_statistics import require
from p12d_statistics import num,integer
NAMES=frozenset(('stats.newcombe_difference_ci','stats.relative_risk_log_ci','stats.odds_ratio_log_ci','stats.proportion_sample_size'))
Z={90:1.6448536269514722,95:1.959963984540054,99:2.5758293035489004}
def compute(route,args,spec):
 a=fields(args,spec);confidence=integer(a['confidence_percent'],90,99);require(confidence in Z,'Confidence must be 90, 95 or 99');z=Z[confidence]
 if route=='stats.proportion_sample_size':
  p=num(a['expected_proportion']);margin=num(a['margin']);require(0<p<1 and 0.001<=margin<=0.5);n=math.ceil(z*z*p*(1-p)/(margin*margin));require(1<=n<=10_000_000)
  r={'minimum_sample_size':n,'expected_proportion':p,'target_margin':margin,'estimated_margin':z*math.sqrt(p*(1-p)/n),'confidence_percent':confidence,'assumption':'Independent simple random sampling, normal approximation; no design effect or nonresponse adjustment'}
 else:
  na=integer(a['total_a'],1,1_000_000);nb=integer(a['total_b'],1,1_000_000);sa=integer(a['success_a'],0,na);sb=integer(a['success_b'],0,nb);pa=sa/na;pb=sb/nb
  base={'rate_a':pa,'rate_b':pb,'confidence_percent':confidence,'orientation':'B compared with A'}
  if route=='stats.newcombe_difference_ci':
   def wilson(p,n):
    d=1+z*z/n;c=(p+z*z/(2*n))/d;w=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d;return max(0,c-w),min(1,c+w)
   la,ua=wilson(pa,na);lb,ub=wilson(pb,nb);diff=pb-pa;lo=max(-1,diff-math.hypot(pb-lb,ua-pa));hi=min(1,diff+math.hypot(ub-pb,pa-la))
   r={**base,'difference':diff,'ci_low':lo,'ci_high':hi,'assumption':'Independent binomial groups, Newcombe Wilson-score approximate interval'}
  else:
   fa=na-sa;fb=nb-sb;require(min(sa,sb,fa,fb)>=5,'Each success/failure cell must have at least five observations for log approximation')
   if route=='stats.relative_risk_log_ci':ratio=pb/pa;se=math.sqrt(1/sb-1/nb+1/sa-1/na);key='relative_risk';method='Independent binomial groups, Katz log risk-ratio approximate interval'
   elif route=='stats.odds_ratio_log_ci':ratio=(sb*fa)/(fb*sa);se=math.sqrt(1/sa+1/fa+1/sb+1/fb);key='odds_ratio';method='Independent binomial groups, log odds-ratio Wald approximate interval'
   else:raise Refused('Unknown comparison')
   r={**base,key:ratio,'ci_low':math.exp(math.log(ratio)-z*se),'ci_high':math.exp(math.log(ratio)+z*se),'assumption':method}
 try:canonical(r)
 except (ValueError,OverflowError):raise Refused('Nonfinite result') from None
 return r
def input_schema(route,example):
 props={}
 for k in example:
  if k=='confidence_percent':props[k]={'type':'integer','enum':[90,95,99]}
  elif k=='margin':props[k]={'type':'number','minimum':0.001,'maximum':0.5}
  elif k=='expected_proportion':props[k]={'type':'number','exclusiveMinimum':0,'exclusiveMaximum':1}
  else:props[k]={'type':'integer','minimum':1 if k.startswith('total') else 0,'maximum':1000000}
 return {'type':'object','properties':props,'required':list(example),'additionalProperties':False}
