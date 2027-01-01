"""Original bounded NASA POWER historical public point values, native-resolution metadata."""
import datetime,math,json,hashlib,urllib.request,urllib.parse
BASE='https://power.larc.nasa.gov/api/temporal/daily/point'
UNITS={'T2M':'C','ALLSKY_SFC_SW_DWN':'kW-hr/m^2/day','PRECTOTCORR':'mm/day','WS10M':'m/s'}
PARAMS=set(UNITS)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**k):raise ValueError('redirect')
def days(a):
 dates=[]
 for k in ('start','end'):
  s=a[k]
  if type(s)is not str or len(s)!=8 or not s.isascii() or not s.isdecimal():raise ValueError('dates')
  d=datetime.datetime.strptime(s,'%Y%m%d').date()
  if d.strftime('%Y%m%d')!=s:raise ValueError('date')
  dates.append(d)
 start,end=dates
 if start<datetime.date(1981,1,1) or not 0<=(end-start).days<=30 or end>=datetime.datetime.now(datetime.timezone.utc).date():raise ValueError('historical range')
 return [(start+datetime.timedelta(days=i)).strftime('%Y%m%d') for i in range((end-start).days+1)]
def plan(a):
 if type(a)is not dict or set(a)!={'lat','lon','start','end','parameters'}:raise ValueError('fields')
 if any(type(a[k])not in (float,int) or not math.isfinite(a[k]) or abs(a[k])>m for k,m in [('lat',90),('lon',180)]):raise ValueError('coordinates')
 days(a);p=a['parameters']
 if type(p)is not list or not 1<=len(p)<=3 or any(type(x)is not str or x not in PARAMS for x in p) or len(set(p))!=len(p):raise ValueError('parameters')
 return BASE+'?'+urllib.parse.urlencode({'latitude':a['lat'],'longitude':a['lon'],'start':a['start'],'end':a['end'],'parameters':','.join(p),'community':'RE','format':'JSON','time-standard':'UTC'})
def project(a,d):
 expected=days(a);g=d['geometry']['coordinates'];h=d['header'];v=d['properties']['parameter'];u=d['parameters']
 if d['geometry']['type']!='Point' or not isinstance(g,list) or len(g)<2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in g[:2]) or abs(g[0]-a['lon'])>.001 or abs(g[1]-a['lat'])>.001:raise ValueError('point mismatch')
 if h['start']!=a['start'] or h['end']!=a['end'] or h['time_standard']!='UTC' or type(h['fill_value']) not in (float,int) or not math.isfinite(h['fill_value']) or set(v)!=set(a['parameters']):raise ValueError('header')
 if any(u[k]['units']!=UNITS[k] or sorted(v[k])!=expected or any(type(x)not in (int,float) or not math.isfinite(x) for x in v[k].values()) for k in a['parameters']):raise ValueError('date/unit/value mismatch')
 missing={k:[day for day in expected if v[k][day]==h['fill_value']] for k in a['parameters']}
 return {'source_scope':'NASA_POWER_GRIDDED_ESTIMATES_MAY_BE_REVISED_NOT_STATION_OR_LIVE_DATA','missing_dates':missing,'valid_observations':{k:len(expected)-len(missing[k]) for k in a['parameters']},'coordinates':g[:2],'time_standard':h['time_standard'],'fill_value':h['fill_value'],'values':v,'parameters':{k:u[k]['units'] for k in a['parameters']}}
