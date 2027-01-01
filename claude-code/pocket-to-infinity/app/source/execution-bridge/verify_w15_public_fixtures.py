"""No-network source projection checks based on actual W15 receipts."""
import json,copy,pathlib
from universe_rest import execute,validate
from pocket_executor import ProviderError,Refused
P=pathlib.Path
cases=json.loads(P('NASA_METADATA_W15_PY.json').read_text())+json.loads(P('NASA_POINTS_W15_PY.json').read_text())
noaa=json.loads(P('NOAA_W15_PY.json').read_text());noaa['route']='noaa_erddap.blended_wind_point';cases.append(noaa)
out=[]
for c in cases:
 r,a,expect=c['route'],c['args'],c['result'];record=expect['records']
 if r.endswith('_parameters'):
  raw={record['code']:{k:record[k] for k in ('community','temporal','name','units','type','calculated')}}
  bad=copy.deepcopy(raw);bad[record['code']]['temporal']='DAILY';neg=[bad,{}]
 elif r.startswith('nasa_power'):
  p=record['parameter'];raw={'geometry':{'type':'Point','coordinates':record['coordinates']},'header':{'fill_value':record['fill_value']},'properties':{'parameter':{p:{**record['periods'],**record['annual_values']}}},'parameters':{p:{'units':record['units']}}}
  bad=copy.deepcopy(raw);bad['geometry']['coordinates'][0]+=1
  bad2=copy.deepcopy(raw);del bad2['properties']['parameter'][p][next(iter(record['annual_values']))]
  neg=[bad,bad2]
 else:
  raw=json.loads(P('NOAA_W15_RAW_FIXTURE.json').read_text());bad=copy.deepcopy(raw);bad['table']['columnUnits'][-1]='guessed';bad2=copy.deepcopy(raw);bad2['table']['rows'][0][2]+=1;neg=[bad,bad2]
 def fetch(url,timeout):assert url==expect['source_url'];return raw
 assert execute(r,validate(r,a),fetch=fetch)==expect
 for n in neg:
  try:execute(r,validate(r,a),fetch=lambda *_:n);raise AssertionError('expected refusal')
  except ProviderError:pass
 out.append({'route':r,'arguments':a,'positive':raw,'negative':neg,'expected':expect,'scope':'actual recorded NOAA fixture' if r.startswith('noaa') else 'synthetic source shape derived from actual projected receipt'})
P('W15_PROJECTION_FIXTURES.json').write_text(json.dumps(out,indent=2))
print('5 exact projection fixtures; 10 malformed source controls refused; no network')
