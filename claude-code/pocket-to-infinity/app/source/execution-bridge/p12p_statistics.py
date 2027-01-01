"""Paired measurement agreement, calibrated comparison and errors-in-variables fit."""
import math
from pocket_executor import fields,canonical
from p12_statistics import require
NAMES=frozenset(('stats.bland_altman','stats.lin_concordance','stats.deming_fit','stats.paired_tolerance_agreement'))
Z={90:1.6448536269514722,95:1.959963984540054,99:2.5758293035489004}
def number(v,lo,hi):
 require(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi);return v
def paired(x,y):
 require(isinstance(x,list) and isinstance(y,list) and 2<=len(x)==len(y)<=256)
 return [number(v,-1e12,1e12) for v in x],[number(v,-1e12,1e12) for v in y]
def moments(x,y):
 n=len(x);ox,oy=x[0],y[0];dx=[v-ox for v in x];dy=[v-oy for v in y];mx=sum(dx)/n;my=sum(dy)/n;cx=[v-mx for v in dx];cy=[v-my for v in dy]
 bias=(oy-ox)+(my-mx);scale=max(abs(bias),*(abs(v) for v in cx),*(abs(v) for v in cy)) or 1.
 cx=[v/scale for v in cx];cy=[v/scale for v in cy]
 return ox+mx,oy+my,sum(v*v for v in cx)/n,sum(v*v for v in cy)/n,sum(v*w for v,w in zip(cx,cy))/n,bias/scale
def compute(route,args,spec):
 a=fields(args,spec);x,y=paired(a['reference'],a['comparison']);n=len(x);d=[v-u for u,v in zip(x,y)]
 if route=='stats.bland_altman':
  bias=sum(d)/n;scale=max(abs(v-bias) for v in d);sd=scale*math.sqrt(sum(((v-bias)/scale)**2 for v in d)/(n-1)) if scale else 0.;z=Z[95]
  r=dict(bias=bias,sample_sd=sd,agreement_low=bias-z*sd,agreement_high=bias+z*sd,pairs=n,assumption='Comparison minus reference; conventional approximate 95% agreement limits assuming independent, approximately normal paired differences with stable spread; not a confidence interval or guarantee')
 elif route=='stats.lin_concordance':
  mx,my,vx,vy,cov,bias=moments(x,y);den=vx+vy+bias*bias;require(den>0,'Concordance undefined for equal constant series')
  r=dict(concordance=max(-1.,min(1.,2*cov/den)),pearson=max(-1.,min(1.,cov/(math.sqrt(vx)*math.sqrt(vy)))) if vx>0 and vy>0 else None,bias_correction=2*(math.sqrt(vx)*math.sqrt(vy))/den if vx>0 and vy>0 else 0.,pairs=n,assumption='Paired population-moment Lin concordance statistic; penalizes location and scale disagreement, not just correlation; no inferential claim')
 elif route=='stats.deming_fit':
  ratio=number(a['error_variance_ratio'],1e-6,1e6);mx,my,vx,vy,cov,_=moments(x,y);require(vx>0 and vy>0 and cov!=0,'Nonzero variance and covariance required')
  delta=vy-ratio*vx;gap=math.hypot(delta,2*math.sqrt(ratio)*cov);slope=(delta+gap)/(2*cov) if delta>=0 else 2*ratio*cov/(gap-delta)
  r=dict(slope=slope,intercept=my-slope*mx,error_variance_ratio=ratio,pairs=n,assumption='Comparison as y and reference as x; fixed supplied y/x measurement-error variance ratio, linear errors-in-variables model, no confidence interval or causal claim')
 else:
  tol=number(a['absolute_tolerance'],0,2e12);conf=a['confidence_percent'];require(type(conf) in (int,float) and conf in Z);under=sum(v < -tol for v in d);over=sum(v > tol for v in d);hits=n-under-over;p=hits/n;z=Z[conf];den=1+z*z/n;center=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
  r=dict(within=hits,below=under,above=over,pairs=n,agreement_fraction=p,wilson_low=max(0.,center-half),wilson_high=min(1.,center+half),absolute_tolerance=tol,confidence_percent=conf,assumption='Inclusive absolute error tolerance; Wilson interval assumes independent pairs from one stable population; no guarantee for future pairs')
 try:canonical(r)
 except (ValueError,OverflowError):require(False,'Nonfinite statistic')
 return r
def input_schema(route,example):
 def n(lo,hi):return {'type':'number','minimum':lo,'maximum':hi}
 def arr():return {'type':'array','minItems':2,'maxItems':256,'items':n(-1e12,1e12)}
 props={k:{'reference':arr(),'comparison':arr(),'error_variance_ratio':n(1e-6,1e6),'absolute_tolerance':n(0,2e12),'confidence_percent':{'type':'integer','enum':[90,95,99]}}[k] for k in example}
 return dict(type='object',required=list(example),properties=props,additionalProperties=False)
