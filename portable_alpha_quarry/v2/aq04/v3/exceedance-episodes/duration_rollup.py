"""Strict exact coarsening of retained AQ04 duration-support receipts, never raw reconstruction."""
import datetime as dt,json,re,sys
from fractions import Fraction
MAX_BYTES=8*1024*1024;MAX_BINS=10000;MAX_INTERVALS=100000;MAX_SECONDS=366*86400
EPOCH=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
CHECKS={'covered_seconds_exact','interval_count_exact','value_seconds_exact','duration_partition_exact','no_overcoverage'}
STATS={'duration_seconds','covered_seconds','uncovered_seconds','interval_count','value_seconds','covered_duration_mean'}
class Refusal(ValueError):pass
def need(ok,reason):
 if not ok:raise Refusal(reason)
def fields(o,keys,reason):need(type(o) is dict and set(o)==keys,reason)
def number(v,lo,hi,reason):need(type(v) is int and lo<=v<=hi,reason);return v
def rational(s):
 need(type(s) is str and len(s)<=512 and re.fullmatch(r'-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?',s) is not None,'rational_invalid');v=Fraction(s);need(str(v)==s,'rational_noncanonical');return v
def instant(s):
 need(type(s) is str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z',s) is not None,'timestamp_invalid')
 try:x=dt.datetime.strptime(s,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)
 except ValueError:raise Refusal('timestamp_invalid')
 d=x-EPOCH;return d.days*86400+d.seconds
def fmt(s):return (EPOCH+dt.timedelta(seconds=s)).isoformat(timespec='seconds').replace('+00:00','Z')
def stats(o,width):
 need(number(o['duration_seconds'],1,MAX_BINS*MAX_SECONDS,'duration_invalid')==width,'duration_invalid');c=number(o['covered_seconds'],0,width,'coverage_invalid');u=number(o['uncovered_seconds'],0,width,'coverage_invalid');n=number(o['interval_count'],0,min(c,MAX_INTERVALS),'count_invalid');need(c+u==width and (c==0)==(n==0),'partition_invalid');v=rational(o['value_seconds']);need(10**100%v.denominator==0 and abs(v)<=c*10**150,'integral_numeric_limit');m=o['covered_duration_mean'];need((c==0 and v==0 and m is None) or (c>0 and rational(m)==v/c),'mean_inconsistent');return c,u,n,v
def emit_stats(width,c,u,n,v):return {'duration_seconds':width,'covered_seconds':c,'uncovered_seconds':u,'interval_count':n,'value_seconds':str(v),'covered_duration_mean':str(v/c) if c else None}
def checks():return dict.fromkeys(CHECKS,True)
def add(rows):return tuple(sum(x[i] for x in rows) for i in range(4))
def rollup(req):
 fields(req,{'report','target_seconds'},'request_schema');r=req['report'];fields(r,{'target_seconds','value_semantics','coverage_policy','bins','summary'},'report_schema');src=number(r['target_seconds'],1,MAX_SECONDS,'resolution_invalid');tgt=number(req['target_seconds'],1,MAX_SECONDS,'resolution_invalid');need(tgt>src and tgt%src==0,'resolution_not_strictly_coarser_multiple');sem,pol=r['value_semantics'],r['coverage_policy'];need(sem in ('constant','interval_average') and pol in ('report','reject'),'policies_invalid');bins=r['bins'];need(type(bins) is list and 1<=len(bins)<=MAX_BINS,'bins_invalid');factor=tgt//src;need(len(bins)%factor==0,'range_alignment');start=None;values=[]
 for i,o in enumerate(bins):
  fields(o,STATS|{'start','end'},'bin_schema');a,b=instant(o['start']),instant(o['end']);start=a if start is None else start;need(start%tgt==0 and a==start+i*src and b==a+src,'grid_invalid');values.append(stats(o,src))
 total=add(values);c,u,n,v=total;need(n<=MAX_INTERVALS,'interval_limit');need(pol!='reject' or u==0,'uncovered_duration_rejected');s=r['summary'];fields(s,STATS|{'checks'},'summary_schema');fields(s['checks'],CHECKS,'checks_invalid');need(all(x is True for x in s['checks'].values()),'checks_invalid');need(stats(s,len(bins)*src)==total,'summary_inconsistent')
 out=[]
 for i in range(0,len(values),factor):
  a=start+i*src;new=add(values[i:i+factor]);out.append({'start':fmt(a),'end':fmt(a+tgt),**emit_stats(tgt,*new)})
 need(add([stats(o,tgt) for o in out])==total,'conservation_failure');return {'target_seconds':tgt,'value_semantics':sem,'coverage_policy':pol,'bins':out,'summary':{**emit_stats(len(bins)*src,*total),'checks':checks()}}
def unique(pairs):
 out={}
 for k,v in pairs:need(k not in out,'duplicate_json_key');out[k]=v
 return out
def main():
 def emit(x,rc):print(json.dumps(x,separators=(',',':'),sort_keys=True));return rc
 try:
  b=sys.stdin.buffer.read(MAX_BYTES+1);need(len(b)<=MAX_BYTES,'input_limit');q=json.loads(b.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refusal('nonfinite')));return emit(rollup(q),0)
 except Refusal as e:return emit({'error':str(e)},2)
 except (ValueError,TypeError,OverflowError,RecursionError,UnicodeError):return emit({'error':'invalid_request'},2)
if __name__=='__main__':sys.exit(main())
