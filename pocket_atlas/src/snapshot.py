"""Prepare the public observations for the offline edition. Run from the project root."""
from pathlib import Path
from datetime import datetime,timezone
from statistics import mean
from collections import defaultdict
from urllib.request import urlopen,Request
import csv,io,json,sys

endpoints={
    'earthquakes':'https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_week.geojson',
    'solar':'https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json',
    'temp':'https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv',
    'co2':'https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_mm_mlo.csv',
    'airports':'https://ourairports.com/data/airports.csv'
}
def fetch(name):
    if len(sys.argv)>1:
        return (Path(sys.argv[1])/(name+'.raw')).read_text(encoding='utf-8-sig')
    with urlopen(Request(endpoints[name],headers={'User-Agent':'PocketAtlas/2.0'}),timeout=35) as f:
        return f.read(30000000).decode('utf-8-sig')

def seismic():
    feed=json.loads(fetch('earthquakes'))
    events=[]
    for feature in feed['features']:
        p=feature['properties']
        if p.get('type')!='earthquake' or p['mag'] is None or p['mag']<2.5:continue
        lon,lat,z=feature['geometry']['coordinates'][:3]
        events.append([feature['id'],p['place'] or 'Unnamed region',p['time'],round(lat,4),round(lon,4),round(z,2),p['mag']])
    return {'asof':feed['metadata']['generated'],'events':sorted(events,key=lambda e:-e[2])}

def magnetic():
    items=json.loads(fetch('solar'))
    return [[int(datetime.fromisoformat(r['time_tag']).replace(tzinfo=timezone.utc).timestamp()*1000),r['Kp']] for r in items if isinstance(r.get('Kp'),(int,float)) and 0<=r['Kp']<=9]

def climate():
    annual={int(x['Year']):float(x['J-D']) for x in csv.DictReader(fetch('temp').splitlines()[1:]) if x['J-D']!='***'}
    carbon=defaultdict(list)
    for row in csv.DictReader(s for s in fetch('co2').splitlines() if s and not s.startswith('#')):
        if float(row['average'])>0:carbon[int(row['year'])].append(float(row['average']))
    return [[year,annual[year],round(mean(carbon[year]),3)] for year in sorted(annual) if len(carbon[year])==12]

def airports():
    places={}
    for row in csv.DictReader(io.StringIO(fetch('airports'))):
        if row['scheduled_service']!='yes' or row['type'] not in ['large_airport','medium_airport','small_airport']:continue
        code=row['iata_code']
        if not code or not code.isalpha() or len(code)!=3:continue
        places[code]=[code,row['municipality'] or row['name'],row['iso_country'],round(float(row['latitude_deg']),5),round(float(row['longitude_deg']),5),row['name']]
    return sorted(places.values())

data={'sources':endpoints,'quakes':seismic(),'kp':magnetic(),'climate':climate(),'airports':airports()}
print('USGS',len(data['quakes']['events']),'earthquakes · NOAA',len(data['kp']),'Kp samples · climate',data['climate'][0],data['climate'][-1],'· airports',len(data['airports']))
bundle=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
Path('dist/observations.js').write_text('const OBS='+bundle+';\n',encoding='utf-8')

