"""Approximate local sky for education and photography. 1950–2050.
Low-order solar and lunar ephemerides use days since J2000 and UTC.
No network, live weather, terrain, time-zone service or event guarantees.
"""
from datetime import datetime,date,time,timezone,timedelta
import math
from math import sin,cos,asin,acos,atan2,tan,sqrt,degrees as deg,radians as rad
from lab_core import tool,require,artifact

_NOW="2024-04-08T18:00:00Z"
_DAY="2025-06-21"
_OBS=dict(timestamp=_NOW,latitude=32.78,longitude=-96.8)
_LOCAL=dict(day=_DAY,latitude=51.48,longitude=0,offset_minutes=60)
_ZERO=datetime(2000,1,1,12,tzinfo=timezone.utc)
_TAU=math.tau


def _timestamp(value):
    dt=datetime.fromisoformat(value.replace("Z","+00:00"))
    require(dt.tzinfo is not None and 1950<=dt.year<=2050,"Use a 1950–2050 ISO 8601 timestamp with UTC offset")
    return dt.astimezone(timezone.utc)


def _start(day,offset):
    require(-720<=offset<=840 and len(day)==10)
    local=datetime.combine(date.fromisoformat(day),time(),timezone(timedelta(minutes=offset)))
    require(1950<=local.year<=2050)
    return local


def _observer(lat,lon):
    require(-90<=lat<=90 and -180<=lon<=180,"Latitude and east longitude must be in degrees")


def _days(dt):
    return (dt-_ZERO).total_seconds()/86400


def _equatorial(l,b,d):
    # Rotate ecliptic into the mean equator of date.
    e=rad(23.439291-.000000356*d)
    x=cos(b)*cos(l)
    y=cos(b)*sin(l)*cos(e)-sin(b)*sin(e)
    z=cos(b)*sin(l)*sin(e)+sin(b)*cos(e)
    return atan2(y,x)%_TAU,asin(max(-1,min(1,z)))


def _sun(d):
    m=rad((357.5291+.98560028*d)%360)
    longitude=rad((280.46646+.98564736*d+1.9148*sin(m)+.01999*sin(2*m)+.00029*sin(3*m)
                   -.00569-.00478*sin(rad(125.04-.0529538*d)))%360)
    ra,dec=_equatorial(longitude,0,d)
    return ra,dec,longitude


def _moon(d):
    # Leading periodic corrections to mean lunar ecliptic longitude,
    # latitude and distance. Perturbations below a few arcminutes omitted.
    L=rad((218.31645+13.17639648*d)%360)
    D=rad((297.85019+12.19074912*d)%360)
    M=rad((357.52911+.98560028*d)%360)
    A=rad((134.9634+13.06499295*d)%360)
    F=rad((93.2721+13.22935024*d)%360)
    lon=L+rad(6.2888*sin(A)+1.274*sin(2*D-A)+.6583*sin(2*D)+.2136*sin(2*A)-.1851*sin(M)
              -.1143*sin(2*F)+.0588*sin(2*D-2*A)+.0571*sin(2*D-M-A)+.0533*sin(2*D+A)
              +.0458*sin(2*D-M)+.041*sin(A-M)-.0347*sin(D)-.0304*sin(M+A))
    lat=rad(5.1281*sin(F)+.2806*sin(A+F)+.2777*sin(A-F)+.1732*sin(2*D-F)+.0554*sin(2*D-A+F)
            +.0463*sin(2*D-A-F)+.0326*sin(2*D+F)+.0172*sin(2*A+F))
    km=(385000.56-20905*cos(A)-3699*cos(2*D-A)-2956*cos(2*D)-570*cos(2*A)
        +246*cos(2*A-2*D)-205*cos(M-2*D)-171*cos(A+2*D)-152*cos(A+M-2*D))
    ra,dec=_equatorial(lon,lat,d)
    return ra,dec,lon,km


def _altaz(d,lat,lon,ra,dec):
    ha=rad((280.46061837+360.98564736629*d+lon)%360)-ra
    p=rad(lat)
    east=-cos(dec)*sin(ha)
    north=sin(dec)*cos(p)-cos(dec)*sin(p)*cos(ha)
    up=sin(p)*sin(dec)+cos(p)*cos(dec)*cos(ha)
    return deg(atan2(up,math.hypot(east,north))),deg(atan2(east,north))%360


def _body(d,lat,lon,moon=False):
    c=_moon(d) if moon else _sun(d)
    angle,bearing=_altaz(d,lat,lon,*c[:2])
    if moon:
        angle-=deg(asin(6378.14/c[3]*cos(rad(angle))))
    return angle,bearing


def _distance(ra,dec,other_ra,other_dec):
    dot=sin(dec)*sin(other_dec)+cos(dec)*cos(other_dec)*cos(ra-other_ra)
    return acos(max(-1,min(1,dot)))


@tool("sky.sun_position","Geometric Sun altitude and azimuth clockwise from north at an ISO timestamp, latitude and east longitude",
      dict(timestamp="2000-01-01T12:00:00Z",latitude=0,longitude=0),{"above_horizon":True})
def sun_position(timestamp:str,latitude:float,longitude:float):
    _observer(latitude,longitude)
    d=_days(_timestamp(timestamp))
    alt,az=_body(d,latitude,longitude)
    return dict(altitude_deg=alt,azimuth_deg=az,above_horizon=alt>0,model="Geometric, no atmospheric refraction")


@tool("sky.moon_position","Estimate parallax-corrected Moon altitude and azimuth, range, illuminated fraction and waxing state",
      _OBS,{"above_horizon":True})
def moon_position(timestamp:str,latitude:float,longitude:float):
    _observer(latitude,longitude)
    d=_days(_timestamp(timestamp))
    sun=_sun(d)
    moon=_moon(d)
    alt,az=_body(d,latitude,longitude,True)
    phase=((moon[2]-sun[2])/_TAU)%1
    angle=_distance(sun[0],sun[1],moon[0],moon[1])
    inc=atan2(149598000*sin(angle),moon[3]-149598000*cos(angle))
    return dict(altitude_deg=alt,azimuth_deg=az,range_km=moon[3],illuminated=(1+cos(inc))/2,
                phase_turns=phase,waxing=phase<.5,above_horizon=alt>0)


def _iso(t):
    return t.isoformat(timespec="seconds")


@tool("sky.lunar_phases","Find the next primary lunar phases by bracketing changes of ecliptic longitude, in UTC",
      dict(timestamp="2024-04-06T00:00:00Z",count=2),{"events":[{"phase":"new"},{"phase":"first quarter"}]})
def lunar_phases(timestamp:str,count:int=4):
    require(1<=count<=24)
    t=_timestamp(timestamp)
    d=_days(t)
    def fraction(x):
        return ((_moon(x)[2]-_sun(x)[2])/_TAU)%1
    base=fraction(d)
    target=math.floor(base*4)+1
    events=[]
    while len(events)<count:
        a,b=d,d+1
        value=fraction(b)
        delta=(value-base)%1.
        if delta>=target/4-base:
            lo,hi=a,b
            for _ in range(21):
                mid=(lo+hi)/2
                if (fraction(mid)-base)%1>=target/4-base:
                    hi=mid
                else:
                    lo=mid
            event=_ZERO+timedelta(days=(lo+hi)/2)
            require(event.year<=2050,"Request fewer phases within the supported date range")
            events.append(dict(phase=("new","first quarter","full","last quarter")[target%4],utc=_iso(event)))
            target+=1
        base=value
        if target>4 and value<.5:
            target-=4
        d=b
        require(d-_days(t)<=count*12+14,"Phase search exceeded its range")
    return dict(events=events,accuracy="Approximate phase times. Use a professional ephemeris for precise timing.")


def _events(start,lat,lon,threshold,moon=False):
    d0=_days(start)
    def altitude(m):
        return _body(d0+m/1440,lat,lon,moon)[0]-threshold
    prev=altitude(0)
    above=prev>=0
    begin=0 if above else None
    times=[]
    windows=[]
    for end in range(5,1441,5):
        current=altitude(end)
        if above!=(current>=0):
            l,r=end-5,end
            for _ in range(16):
                mid=(l+r)/2
                if (altitude(mid)>=0)==above:
                    l=mid
                else:
                    r=mid
            cut=(l+r)/2
            times.append((cut,"fall" if above else "rise"))
            if above:
                windows.append((begin,cut))
            else:
                begin=cut
            above=not above
        prev=current
    if above:
        windows.append((begin,1440))
    def stamp(m):
        return _iso(start+timedelta(minutes=m))
    return dict(crossings=[{"direction":direction,"time":stamp(m)} for m,direction in times],
                intervals=[[stamp(a),stamp(b)] for a,b in windows],minutes_above=sum(b-a for a,b in windows),
                state="crossings" if times else "always_above" if above else "always_below")


@tool("sky.daylight","Sunrise, sunset and civil, nautical and astronomical twilight for a local date with fixed UTC offset",
      _LOCAL,{"sun":{"state":"crossings"},"astronomical":{"state":"always_above"}})
def daylight(day:str,latitude:float,longitude:float,offset_minutes:int=0):
    _observer(latitude,longitude)
    start=_start(day,offset_minutes)
    results={key:_events(start,latitude,longitude,level) for key,level in
            (("sun",-.833),("civil",-6),("nautical",-12),("astronomical",-18))}
    return dict(**results,method="Fixed offset, level horizon, 5-minute brackets. Brief grazing events can be missed.")


@tool("sky.moon_windows","Find the Moon's forecast rise and set intervals over a local civil date, accounting for parallax",
      _LOCAL,{"state":"crossings"})
def moon_windows(day:str,latitude:float,longitude:float,offset_minutes:int=0):
    _observer(latitude,longitude)
    return _events(_start(day,offset_minutes),latitude,longitude,-.83,True)


@tool("sky.shadows","Predict the ground shadow vector of a vertical object on flat terrain at several capture times",
      dict(timestamps=["2024-03-20T12:00:00Z","2024-03-20T00:00:00Z"],latitude=50,longitude=0,height_m=2),
      {"lit_count":1})
def shadows(timestamps:list[str],latitude:float,longitude:float,height_m:float):
    _observer(latitude,longitude)
    require(height_m>0 and timestamps)
    rows=[]
    for stamp in timestamps:
        alt,az=_body(_days(_timestamp(stamp)),latitude,longitude)
        if alt<=0:
            rows.append(None)
        else:
            length=height_m/tan(rad(alt))
            rows.append(dict(length_m=length,bearing_deg=(az+180)%360,east_m=-length*sin(rad(az)),north_m=-length*cos(rad(az))))
    return dict(shadows=rows,lit_count=sum(x is not None for x in rows),assumption="Level ground with no obstruction")


@tool("sky.array_exposure","Estimate geometric direct-beam hours at multiple panel tilts and select the best angle for the date",
      dict(day="2025-03-20",latitude=40,longitude=0,tilts=[0,40,80],azimuth=180),{"best_tilt":40})
def exposure(day:str,latitude:float,longitude:float,tilts:list[float],azimuth:float,offset_minutes:int=0):
    _observer(latitude,longitude)
    require(tilts and min(tilts)>=0 and max(tilts)<=90 and 0<=azimuth<=360)
    start=_days(_start(day,offset_minutes))
    sun=[_body(start+(i+.5)/288,latitude,longitude) for i in range(288)]
    normal=[(sin(rad(a)),cos(rad(a))*cos(rad(b-azimuth))) for a,b in sun if a>0]
    hours=[]
    for tilt in tilts:
        flat,side=cos(rad(tilt)),sin(rad(tilt))
        hours.append(sum(max(0,v*flat+h*side) for v,h in normal)/12)
    return dict(best_tilt=tilts[hours.index(max(hours))] if normal else None,hours=hours,
                model="Idealized projection only. Weather, shading and equipment efficiency excluded.")


@tool("sky.photo_schedule","Plan blue-hour, golden-hour and direct light intervals with an optional obstruction angle for a photo shoot",
      {**_LOCAL,"minimum_deg":0},{"sample_minutes":1})
def photo(day:str,latitude:float,longitude:float,offset_minutes:int=0,minimum_deg:float=0):
    start=_start(day,offset_minutes)
    _observer(latitude,longitude)
    require(0<=minimum_deg<=85)
    windows=[]
    current=None
    for minute in range(1441):
        alt,bearing=_body(_days(start)+minute/1440,latitude,longitude)
        key=("blue" if -6<=alt<-4 else "golden" if -4<=alt<=6 else "daylight" if alt>6 else "night")
        if key!=current or minute==1440:
            if current:
                windows[-1]["end"]=_iso(start+timedelta(minutes=minute))
            if minute==1440:break
            windows.append(dict(light=key,start=_iso(start+timedelta(minutes=minute)),bearing_deg=bearing,unobstructed_minutes=0))
            current=key
        windows[-1]["unobstructed_minutes"]+=int(alt>=minimum_deg)
    return dict(windows=windows,sample_minutes=1,offset_minutes=offset_minutes)


# Bright star positions rounded from J2000 catalogue values. Hours, degrees,
# visual magnitude. Proper motion, precession and extinction are excluded.
_STARS=[
    ("Sirius",6.7525,-16.716,-1.46),("Canopus",6.3992,-52.696,-.74),("Arcturus",14.261,19.182,-.05),
    ("Vega",18.6156,38.784,.03),("Capella",5.2782,45.998,.08),("Rigel",5.2423,-8.202,.13),
    ("Procyon",7.655,5.225,.34),("Betelgeuse",5.9195,7.407,.42),("Achernar",1.6286,-57.237,.46),
    ("Hadar",14.0637,-60.373,.61),("Altair",19.8464,8.868,.77),("Acrux",12.4433,-63.099,.77),
    ("Aldebaran",4.5987,16.509,.86),("Antares",16.49,-26.432,.91),("Spica",13.4199,-11.161,.97),
    ("Pollux",7.7553,28.026,1.14),("Fomalhaut",22.9608,-29.622,1.16),("Deneb",20.6906,45.28,1.25),
    ("Regulus",10.1395,11.967,1.35),("Adhara",6.9771,-28.972,1.50),("Castor",7.5767,31.888,1.58),
    ("Bellatrix",5.4188,6.35,1.64),("Elnath",5.4382,28.608,1.65),("Alnilam",5.6036,-1.202,1.69),
    ("Alnitak",5.6793,-1.942,1.74),("Mintaka",5.5334,-.299,2.23),("Dubhe",11.0621,61.751,1.79),
    ("Merak",11.0307,56.382,2.37),("Phecda",11.8972,53.695,2.44),("Megrez",12.257,57.033,3.31),
    ("Alioth",12.9005,55.96,1.76),("Mizar",13.3987,54.925,2.23),("Alkaid",13.7924,49.313,1.86),
    ("Polaris",2.5303,89.264,1.98),("Sadr",20.3705,40.257,2.23),("Albireo",19.512,27.96,3.05),
    ("Rigil Kentaurus",14.6601,-60.834,-.27),("Gacrux",12.5194,-57.113,1.63),("Mimosa",12.7953,-59.689,1.25),
    ("Imai",12.2524,-58.749,2.79),("Shedar",.675,56.537,2.24),("Caph",.1529,59.15,2.28),
    ("Navi",.9451,60.717,2.47),("Ruchbah",1.43,60.235,2.68),("Segin",1.9066,63.67,3.37)]
_SAMPLE=dict(timestamp="2025-01-15T22:00:00Z",latitude=51.48,longitude=0)


@tool("sky.visible_stars","Rank selected bright stars above the geometric horizon by magnitude and list sky directions",
      _SAMPLE,{"dark":True,"catalog_size":45})
def stars(timestamp:str,latitude:float,longitude:float,minimum_deg:float=0):
    _observer(latitude,longitude)
    d=_days(_timestamp(timestamp))
    require(0<=minimum_deg<90)
    sky=[]
    for name,ra,dec,mag in _STARS:
        alt,az=_altaz(d,latitude,longitude,rad(15*ra),rad(dec))
        if alt>=minimum_deg:
            sky.append(dict(star=name,altitude_deg=alt,azimuth_deg=az,magnitude=mag))
    return dict(stars=sorted(sky,key=lambda r:r["magnitude"]),catalog_size=len(_STARS),
                dark=_body(d,latitude,longitude)[0]<=-18,model="Rounded J2000 positions. Visibility is geometric.")


@tool("sky.finder_chart","Draw a downloadable overhead finder chart for the selected time and location with bright stars and constellation lines",
      _SAMPLE,{"projection":"zenith equidistant"})
def chart(timestamp:str,latitude:float,longitude:float):
    when=_timestamp(timestamp)
    info=stars(timestamp,latitude,longitude)
    xy={}
    for r in info["stars"]:
        radius=(1-r["altitude_deg"]/90)*336
        bearing=rad(r["azimuth_deg"])
        xy[r['star']]=(420-radius*sin(bearing),442-radius*cos(bearing))
    paths=[["Dubhe","Merak","Phecda","Megrez","Dubhe"],["Megrez","Alioth","Mizar","Alkaid"],
           ["Betelgeuse","Bellatrix","Mintaka","Alnilam","Alnitak","Betelgeuse"],["Mintaka","Rigel"],
           ["Caph","Shedar","Navi","Ruchbah","Segin"],["Deneb","Sadr","Albireo"],["Gacrux","Acrux"],["Imai","Mimosa"]]
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="900" viewBox="0 0 840 900" font-family="DejaVu Sans, sans-serif" role="img">',
        '<title>Night sky finder</title><defs><radialGradient id="h"><stop stop-color="#101935"/><stop offset=".78" stop-color="#172b54"/><stop offset="1" stop-color="#294966"/></radialGradient></defs>',
        '<rect width="840" height="900" fill="#070e20"/><text x="48" y="48" font-size="22" fill="#f5f9ff">Bright stars</text>',
        f'<text x="790" y="46" text-anchor="end" font-size="14" fill="#9db8d8">{when.strftime("%Y-%m-%d   %H:%M UTC")}</text>',
        '<circle cx="420" cy="442" r="336" fill="url(#h)" stroke="#6daec4"/>']
    for radius in (112,224):
        svg.append(f'<circle cx="420" cy="442" r="{radius}" fill="none" stroke="#8ac7e1" stroke-opacity=".25" stroke-dasharray="4 7"/>')
    for j in range(0,360,10):
        r=rad(j)
        x,y=420-336*sin(r),442-336*cos(r)
        length=16 if j%90==0 else 8
        svg.append(f'<path d="M{x:.2f} {y:.2f}l{-length*sin(r):.2f} {-length*cos(r):.2f}" stroke="#56afbc"/>')
        if j%90==0:
            svg.append(f'<text x="{420-371*sin(r):.1f}" y="{448-371*cos(r):.1f}" fill="#87ebed" font-size="17" text-anchor="middle">{"NESW"[j//90]}</text>')
    for path in paths:
        for a,b in zip(path,path[1:]):
            if a in xy and b in xy:
                u,v=xy[a];x,y=xy[b]
                svg.append(f'<path d="M{u:.2f} {v:.2f}L{x:.2f} {y:.2f}" stroke="#89a6ec" stroke-opacity=".58" fill="none"/>')
    boxes=[]
    labelled=[]
    for row in info["stars"]:
        star=row["star"]
        x,y=xy[star]
        r=3.6-.6*row["magnitude"]
        color="#ffdbad" if star in ("Aldebaran","Antares","Betelgeuse","Arcturus") else "#eefbff"
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{2*r:.2f}" fill="{color}" opacity=".14"/><circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{color}"><title>{star}</title></circle>')
        width=len(star)*7.5+6
        for left,top in ((x+9,y-8),(x-width-9,y-8),(x-width/2,y+11),(x-width/2,y-27)):
            if any(left<u+w+3 and u<left+width+3 and top<v+19 and v<top+19 for u,v,w in boxes):continue
            if any(left-4<u<left+width+4 and top-4<v<top+20 for u,v in xy.values()):continue
            boxes.append((left,top,width))
            labelled.append(star)
            svg.append(f'<text x="{left+2:.2f}" y="{top+13:.2f}" font-size="12" fill="#e8f2ff">{star}</text>')
            break
    svg.append(f'<text x="48" y="847" fill="#e9f6ff" font-size="16">{latitude:.3f}° latitude   ·   {longitude:.3f}° longitude   ·   {len(xy)} stars above horizon</text>')
    state="Astronomical darkness" if info["dark"] else "Twilight or daylight"
    svg.append(f'<text x="48" y="874" fill="#96b2cd" font-size="13">{state}   ·   Face north and hold overhead   ·   Approximate J2000 positions</text></svg>')
    return artifact("sky.svg","image/svg+xml","".join(svg),shown=len(xy),labels=labelled,projection="zenith equidistant")

