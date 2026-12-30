import {S,location,pathSpec,instant,date,lat,lon,zone,limit,round,iso,demand} from './core.mjs';
import {parseCoord,describeCoord,utm,unproject} from './coordinates.mjs';
import {simple,inverse,destination,route,nearestLeg,corridor,resample,simplify,bestOrder,rendezvous} from './geometry.mjs';
import {localFrame,survey,trackStats,journey,routeGeoJSON} from './survey.mjs';
import {checkZone,parseInstant,pickLocal,localChoices,zoneChanges,commonHours,atTime,local} from './time.mjs';
import {phase,nextPhases,formatPosition,sidereal,subsolar,horizontal,separation} from './sky.mjs';
import {solarDay,lightWindows,lunarDay,shadow,series,night,observing,compareNights,targetTrack} from './events.mjs';
import {worldSvg,skySvg} from './visual.mjs';
import {artifact,calendarPlan,reportHtml,dailyCSV} from './outputs.mjs';
import {seasons,solarTime,dialReading,solarPlane,alignSun} from './solar.mjs';
import {sundial,dialSvg} from './dial.mjs';
import {finder,camera} from './finder.mjs';

// Keep the top-level result contract explicit. Nested result records may gain
// additional measurements in compatible revisions. Every value is tree-checked.
const real={type:'number'},integer={type:'integer'},str={type:'string'},bool={type:'boolean'};
const rec={type:'object',additionalProperties:true};
const nullable=spec=>S.one(spec,{type:'null'});
const rows=(max=4000)=>S.list(rec,0,max);
const fileOut=S.obj({filename:str,mediaType:str,bytes:integer,sha256:str,content:str});
const ptOut={...S.obj({lat,lon}),additionalProperties:true};
const output=properties=>({...S.obj(properties),additionalProperties:true});
const place={place:location},on={place:location,date},now={place:location,at:instant};
const path={places:pathSpec()},ends={from:location,to:location};
const target=S.text(64,'Sun, Moon, a planet other than Earth, an indexed name or a catalog ID such as M31, NGC 224 or HIP 32349.');
const clock=S.text(8,'Local time HH:MM or HH:MM:SS.');
const timeOpt={time:clock,fold:S.pick('earlier','later')};
const filter={limit,minPopulation:S.int(0,100000000)};
const speedKph=S.num(.1,4000,'Assumed constant speed in kilometres per hour.');
const sunBelow=S.num(-30,0,'Keep intervals when the Sun is below this elevation in degrees.');
const minAltitude=S.num(-10,89,'Minimum elevation of the target above the horizon in degrees.');
const moonBelow=S.num(-30,45,'Maximum permitted Moon altitude in degrees.');
const minMinutes=S.int(0,1440);
const darkOpt={sunBelow,moonBelow,minMinutes};
const visOpt={...darkOpt,minAltitude,minMoonAngle:S.num(0,180)};
const skyline={maxMagnitude:S.num(-2,16,'Numerical magnitude cutoff for named stars.')};
const exampleDate='2026-01-09';
const jan='2026-01-10T04:30:00Z';
const day={place:'New York',date:exampleDate};
const atNY={place:'New York',at:jan};
const coast=['Seattle','Portland, OR, US','San Francisco, CA, US'];
const pacific=['Tokyo','Seattle'];
const ground=S.obj({lat,lon},{heightM:S.num(-500,100000)});
const pickTarget={...day,target:'Sirius'};

export function routes(world,sky,earth) {
  const byName=new Map();
  const add=(id,group,description,required,optional,outputs,example,run)=>{
    const name='field.'+id;
    demand(!byName.has(name),'DUPLICATE','Duplicate operation in the reviewed tool set.');
    const descriptor={name,description,inputSchema:S.obj(required,optional),outputSchema:output(outputs),
      annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}};
    byName.set(name,{descriptor,group,example,run});
  };
  function site(x) {
    const p=world.resolve(x);
    checkZone(p.zone);
    return p;
  }
  const resolvePath=x=>x.places.map(world.resolve);
  function moment(p,x) {
    return pickLocal(x.date,x.time??'22:00',p.zone,x.fold);
  }

  add('place_search','Places','Search the indexed populated places by name, transliteration, prefix or alias. Exact names come first.',
    {query:S.text(128)},{country:S.text(80),limit,exact:S.bool()},{hits:rows(50),exactCount:integer},
    {query:'Portland',country:'US'},x=>world.find(x.query,x));
  add('country_profile','Places','Look up an indexed country, capital, currencies, language tags, neighbors and largest indexed places.',
    {country:S.text(80)}, {},{code:str,name:str,capital:str,indexedPlaces:integer,largest:rows(8)},
    {country:'Japan'},x=>world.country(x.country));
  add('nearby','Places','Find the closest indexed places within a spherical radius, optionally filtering population or country.',
    place,{...filter,radiusKm:S.num(0,20100),country:S.text(80)},{center:ptOut,within:integer,places:rows(50)},
    {place:{lat:47.62,lon:-122.34},radiusKm:25,limit:4},x=>world.nearby(world.resolve(x.place),x));
  add('place_box','Places','Count and rank populated places inside a latitude and longitude box. West greater than east wraps the date line.',
    {south:lat,west:lon,north:lat,east:lon},filter,{within:integer,crossesDateLine:bool,places:rows(50)},
    {south:-25,north:-10,west:175,east:-175},x=>world.bounds(x));
  add('rendezvous','Places','Minimize the longest straight-line trip from up to twelve origins to a common indexed city.',
    {places:pathSpec(2,12)},filter,{evaluated:integer,candidates:rows(50)},
    {places:['Seattle','San Francisco, CA, US'],minPopulation:50000,limit:3},
    x=>rendezvous(world,resolvePath(x),x.limit,x.minPopulation));

  add('coordinates','Geodesy','Parse signed decimal degrees or DMS into latitude, longitude, normalized DMS, geo URI and GeoJSON order.',
    {text:S.text(150)}, {},{lat,lon,dms:str,geoURI:str,geojson:rec},
    {text:'35° 30′ 0″ S, 149° 15′ 0″ E'},x=>describeCoord(parseCoord(x.text)));
  add('to_utm','Geodesy','Project a place into its natural WGS84 UTM zone in metres, including Norway and Svalbard exceptions.',
    place,{},{zone:integer,hemisphere:str,northing:real,easting:real,epsg:integer},
    {place:{lat:48.8583,lon:2.2945}},x=>utm(world.resolve(x.place)));
  add('from_utm','Geodesy','Convert WGS84 UTM easting and northing back to geographic coordinates.',
    {zone:S.int(1,60),hemisphere:S.pick('N','S'),easting:S.num(100000,900000),northing:S.num(0,10000000)},
    {},{lat,lon},{zone:31,hemisphere:'N',easting:448252,northing:5411944},unproject);
  add('local_frame','Geodesy','Convert WGS84 positions and ellipsoid heights to local east, north and up offsets and slant ranges.',
    {origin:ground,points:S.list(ground,1,500)}, {},{origin:ptOut,offsets:rows(500)},
    {origin:{lat:0,lon:0},points:[{lat:0,lon:.001,heightM:15}]},x=>localFrame(x.origin,x.points));
  add('distance','Geodesy','Find great-circle distance, midpoint, initial and final true bearings between two places.',
    ends, {},{from:ptOut,to:ptOut,km:real,mi:real,initialDeg:nullable(real),midpoint:nullable(ptOut)},
    {from:'Seattle',to:'Tokyo'},x=>inverse(world.resolve(x.from),world.resolve(x.to)));
  add('destination','Geodesy','Find the endpoint given a start, initial true bearing in degrees and spherical distance.',
    {from:location,bearing:S.num(0,360),km:S.num(0,40030)}, {},{lat,lon},
    {from:'Quito',bearing:72,km:48},x=>simple(destination(world.resolve(x.from),x.bearing,x.km)));
  add('survey','Geodesy','Measure a simple spherical polygon and test locations for inclusion or distance to its boundary.',
    {vertices:pathSpec(3,128)},{probes:pathSpec(0,200)},{areaKm2:real,hectares:real,perimeterKm:real,tests:rows(200)},
    {vertices:[{lat:1,lon:179},{lat:1,lon:-179},{lat:-1,lon:-179},{lat:-1,lon:179}],probes:[{lat:0,lon:180}]},
    x=>survey(x.vertices.map(world.resolve),x.probes?.map(world.resolve)));

  add('route','Journeys','Measure a multi-leg direct itinerary with bearings, times and ordered rows ready for Pocket exchange tools.',
    path,{speedKph},{places:rows(128),legs:rows(127),totalKm:real,exchangePoints:S.list({type:'array'},2,128)},
    {places:coast,speedKph:120},x=>route(resolvePath(x),x.speedKph));
  add('stop_order','Journeys','Reorder up to 14 stops for the shortest total great-circle distance, fixing the start and optionally returning.',
    {places:pathSpec(2,14)},{roundTrip:S.bool()},{order:S.list(integer,2,15),ordered:rows(15),optimizedKm:real,savedKm:real},
    {places:[coast[0],coast[2],coast[1]],roundTrip:false},x=>bestOrder(resolvePath(x),x.roundTrip));
  add('snap','Journeys','Project a point to its nearest leg and measure distance along and away from a finite spherical route.',
    {...path,point:location},{},{leg:integer,position:ptOut,alongKm:real,crossTrackKm:real},
    {places:coast,point:'Salem, OR, US'},x=>nearestLeg(resolvePath(x),world.resolve(x.point)));
  add('corridor','Journeys','Find nearby towns along a route, choosing short side trips and listing them in travel order.',
    {places:pathSpec(2,16),radiusKm:S.num(.01,1000)},filter,{within:integer,lengthKm:real,places:rows(50)},
    {places:[coast[0],coast[2]],radiusKm:100,minPopulation:300000},x=>corridor(world,resolvePath(x),x));
  add('resample','Journeys','Resample a track at equal travel distances, retaining the first and last positions.',
    {...path,count:S.int(2,2000)}, {},{km:real,spacingKm:real,points:rows(2000)},
    {places:pacific,count:9},x=>resample(resolvePath(x),x.count));
  add('simplify','Journeys','Reduce track vertices under a spherical perpendicular-error tolerance in metres.',
    {places:pathSpec(2,1024),toleranceM:S.num(.01,1000000)},{},{original:integer,retained:integer,points:rows(1024)},
    {places:[{lat:0,lon:0},{lat:0,lon:.4},{lat:0,lon:1}],toleranceM:5},x=>simplify(resolvePath(x),x.toleranceM));
  const sample=S.obj({lat,lon,at:instant},{elevationM:S.num(-11000,100000)});
  add('track_stats','Journeys','Analyze timed GPS samples. Exclude gaps from movement, speed, ascent and descent.',
    {points:S.list(sample,2,1500)},{gapMinutes:S.num(.1,1440),movingKph:S.num(0,1000)},
    {km:real,observedSeconds:real,gapCount:integer,ascentM:nullable(real),sections:rows(1500)},
    {points:[{lat:40,lon:-74,at:'2026-02-02T11:00Z',elevationM:14},{lat:40.01,lon:-74,at:'2026-02-02T11:12Z',elevationM:27}]},
    x=>trackStats(x.points,x));
  add('journey','Journeys','Estimate local arrivals across zones and time spent travelling in daylight at constant direct speed.',
    {...path,depart:instant,speedKph},{dwellMinutes:S.int(0,1440)},
    {stops:rows(128),elapsedMinutes:real,travelDaylightMinutes:real,travelNightMinutes:real},
    {places:pacific,depart:'2026-06-21T08:00Z',speedKph:880},
    x=>journey(x.places.map(site),parseInstant(x.depart),x.speedKph,x.dwellMinutes));

  add('local_clock','Time','Resolve a local wall time into all valid UTC choices, identifying missing or repeated times.',
    {...on,time:clock}, {},{zone:str,kind:str,choices:rows(3)},
    {place:'New York',date:'2026-11-01',time:'01:30'},x=>localChoices(x.date,x.time,site(x.place).zone));
  add('clock_changes','Time','Find offset transitions, gaps and folds for a place over a calendar period.',
    {...on,days:S.int(1,730)}, {},{zone:str,changes:rows(24)},
    {place:'New York',date:'2026-01-01',days:365},x=>zoneChanges(x.date,site(x.place).zone,x.days));
  add('meeting_hours','Time','Intersect local working hours across zones, with weekday, duration and daylight-saving rules.',
    {places:pathSpec(2,12),date},{days:S.int(1,31),startHour:S.int(0,23),endHour:S.int(1,24),minutes:S.int(1,1440),weekdays:S.bool()},
    {anchorZone:str,windows:rows(100)},
    {places:['New York','London, GB'],date:'2026-03-10',days:3,weekdays:true},x=>commonHours(x.places.map(site),x.date,x));

  add('daylight','Light','Compute sunrise, sunset, peak elevation and civil, nautical and astronomical twilight for a local calendar day.',
    on, {},{place:ptOut,dayHours:real,standard:rec,standardDaylightMinutes:real,civil:rec,nautical:rec,astronomical:rec},
    {place:'Reykjavík',date:'2026-06-21'},x=>solarDay(site(x.place),x.date));
  add('light_windows','Light','Schedule golden hour, blue hour, night and a custom solar altitude band for photography.',
    on,{low:S.num(-90,90),high:S.num(-90,90)},{golden:rows(),blue:rows(),custom:rows(),astronomicalDark:rows()},
    {place:'Paris, FR',date:'2026-05-08',low:2,high:12},x=>lightWindows(site(x.place),x.date,x));
  add('shadow','Light','Determine a vertical object’s shadow length and true direction on level ground at a supplied instant.',
    {...now,heightM:S.num(.001,10000)}, {},{heightM:real,sunAltitudeDeg:real,lengthM:nullable(real),bearingDeg:nullable(real)},
    {place:'Tokyo',at:'2026-03-21T03:00Z',heightM:2},x=>shadow(site(x.place),parseInstant(x.at),x.heightM));
  add('light_almanac','Light','Produce a daily daylight and lunar illumination time series and spreadsheet-ready CSV.',
    {...on,days:S.int(1,366)}, {},{place:ptOut,rows:rows(366),file:fileOut},
    {...day,days:14},async x=>{const s=series(site(x.place),x.date,x.days);
      return {...s,file:await artifact('field-almanac.csv','text/csv',dailyCSV(s))};});

  add('seasons','Light','Calculate the two solstices and two equinoxes of a year in UTC and a selected place’s local time.',
    {...place,year:S.int(2000,2049)}, {},{year:integer,zone:str,events:rows(4)},
    {place:'Sydney, AU',year:2026},x=>seasons(site(x.place),x.year));
  add('solar_time','Light','Calculate apparent solar time, the equation of time, the clock correction and upper meridian transits.',
    now,{},{solarTime:str,clockCorrectionMinutes:real,equationMinutes:real,meridian:rows(3)},
    {place:'London, GB',at:'2026-02-11T12:00Z'},x=>solarTime(site(x.place),parseInstant(x.at)));
  add('dial_reading','Light','Recover possible civil times for a sundial reading on a local date, accounting for clock changes.',
    {...on,reading:S.text(5,'Apparent solar time HH:MM')},{},{reading:str,matches:rows(3)},
    {...day,reading:'12:00'},x=>dialReading(site(x.place),x.date,x.reading));
  add('sundial','Light','Make a printable horizontal sundial and matching cut-out triangular style for 12° to 78° absolute latitude.',
    place,{},{styleAngleDeg:real,lines:rows(33),file:fileOut},{place:'Sydney, AU'},
    async x=>{const dial=sundial(world.resolve(x.place));
      return {...dial,file:await artifact('field-sundial.svg','image/svg+xml',dialSvg(dial))};});
  add('sun_alignment','Light','Find dates when the Sun crosses a set altitude close to a compass bearing or in the direction of a landmark.',
    on,{bearing:S.num(0,360),toward:location,days:S.int(1,366),altitude:S.num(-10,85),
      event:S.pick('rising','setting','both'),tolerance:S.num(.01,180),limit},
    {bearingDeg:real,evaluatedCrossings:integer,matched:integer,closest:nullable(rec),events:rows(50)},
    {place:'New York',date:'2026-05-01',bearing:299,event:'setting',days:100,tolerance:.5},
    x=>alignSun(site(x.place),x.toward===undefined?null:world.resolve(x.toward),x));
  add('solar_plane','Light','Integrate extraterrestrial direct radiation on a tilted surface across the local day. Omits air, weather and losses.',
    {...on,tilt:S.num(0,90,'Inclination above horizontal.'),azimuth:S.num(0,360,'Facing angle clockwise from true north.')},
    {areaM2:S.num(.01,1000000)},{planeKWhM2:real,horizontalKWhM2:real,incidentKWh:real,periods:rows(50)},
    {place:'Seattle',date:'2026-01-21',tilt:52,azimuth:180,areaM2:3},x=>solarPlane(site(x.place),x.date,x));

  add('moon_day','Sky','Find topocentric moonrise, moonset, maximum elevation and the phase at the middle of a local day.',
    on, {},{standard:rec,phaseAtMidday:rec,peak:rec},day,x=>lunarDay(site(x.place),x.date));
  add('lunar_phases','Sky','Estimate current lunar illumination, waxing or waning, and the next four principal phases.',
    {at:instant}, {},{phase:rec,upcoming:S.list(rec,4,4)},{at:'2026-01-01T00:00Z'},
    x=>{const t=parseInstant(x.at);return {phase:phase(t),upcoming:nextPhases(t)};});
  add('dark_sky','Sky','Find dark intervals satisfying Sun and Moon altitude limits during a local noon-to-noon night.',
    on,darkOpt,{qualifiedMinutes:real,darkMinutes:real,windows:rows(),dark:rows()},
    {place:'Tucson, US',date:'2026-01-18'},x=>night(site(x.place),x.date,x));
  add('star_search','Sky','Search the IAU names, designations, constellation codes, J2000 coordinates and reported magnitudes.',
    {},{query:S.text(64),constellation:S.text(3),limit,...skyline},{matches:integer,stars:rows(50)},
    {constellation:'Ori',maxMagnitude:3},x=>sky.search(x));
  const category=S.pick('any','star','deep','galaxy','cluster','nebula','remnant','other');
  const selection={limit,category,constellation:S.text(3,'IAU three-letter abbreviation, e.g. Ori.'),
    maxMagnitude:S.num(-2,25,'Faintest included V magnitude. Excludes entries with missing V when supplied.'),messierOnly:S.bool()};
  add('object_search','Sky','Look up galaxies, nebulae, clusters and stars in HYG and OpenNGC by common name, catalog number or constellation.',
    {},{query:S.text(80),...selection},{matches:integer,objects:rows(50),credit:rec},
    {query:'Andromeda Galaxy'},x=>sky.catalogSearch(x));
  add('visible_objects','Sky','Find bright catalog targets high enough over the horizon. Sort by V magnitude and elevation. Reports daylight separately.',
    now,{...selection,minAltitude},{utc:str,sunAltitudeDeg:real,dark:bool,matches:integer,objects:rows(50),credit:rec},
    {...atNY,category:'nebula',maxMagnitude:9},x=>sky.visible(parseInstant(x.at),site(x.place),x));
  add('identify','Sky','Identify candidate stars, planets or deep-sky objects near an observed altitude and true bearing. Accounts for lunar parallax.',
    {...now,altitudeDeg:S.num(-90,90),azimuthDeg:S.num(0,360,'Degrees clockwise from true north.')},
    {limit,category,radiusDeg:S.num(.001,30),maxMagnitude:selection.maxMagnitude},
    {utc:str,rightAscensionDeg:real,declinationDeg:real,matches:integer,candidates:rows(50),credit:rec},
    {...atNY,altitudeDeg:32,azimuthDeg:180,radiusDeg:12},x=>sky.identify(parseInstant(x.at),site(x.place),x));
  add('camera_frame','Sky','Calculate rectilinear camera field of view, image scale and rotated coverage of a deep-sky target. No telescope control.',
    {sensorWidthMm:S.num(.1,200),sensorHeightMm:S.num(.1,200),focalMm:S.num(1,80000)},
    {target,pixelMicrons:S.num(.1,100),rotationDeg:S.num(-360,360,'Position angle of image up, east of celestial north.')},
    {widthDeg:real,heightDeg:real,diagonalDeg:real,projection:str},
    {sensorWidthMm:23.5,sensorHeightMm:15.6,focalMm:400,pixelMicrons:3.76,target:'M31',rotationDeg:125},x=>camera(sky,x));
  add('finder_chart','Exports','Draw a printable narrow-field SVG chart centered on one target, with colored stars, deep-sky objects and an angular grid.',
    {...now,target},{diameterDeg:S.num(.25,64),maxMagnitude:S.num(-2,6.5),deepLimit:S.num(0,20),showGrid:S.bool()},
    {target:str,center:rec,diameterDeg:real,starCount:integer,deepCount:integer,credit:rec,file:fileOut},
    {...atNY,target:'M42',diameterDeg:10},async x=>{
      const {svg,...meta}=finder(sky,site(x.place),parseInstant(x.at),x);
      return {...meta,file:await artifact('field-finder.svg','image/svg+xml',svg)};
    });
  add('position','Sky','Locate a solar-system body, named star or catalog target in local horizontal and topocentric equatorial coordinates.',
    {...now,target}, {},{target:str,utc:str,local:str,altitudeDeg:real,azimuthDeg:nullable(real),aboveGeometricHorizon:bool},
    {...atNY,target:'Jupiter'},x=>formatPosition(parseInstant(x.at),site(x.place),sky.target(x.target)));
  add('sky_now','Sky','List bodies geometrically above a site at an instant, with altitude, true azimuth and local sidereal time.',
    now,{...skyline,minAltitude},{place:ptOut,siderealHours:real,subsolar:ptOut,above:rows(460)},
    atNY,x=>{const t=parseInstant(x.at),p=site(x.place);
      return {place:p,...atTime(t,p.zone),siderealHours:round(((sidereal(t)+p.lon+360)%360)/15,6),
        subsolar:simple(subsolar(t)),above:sky.above(t,p,x)};});
  add('target_track','Sky','Sample the local position of one celestial target across a specified time interval.',
    {...now,target,hours:S.num(.1,48),minutes:S.int(5,120)}, {},{target:str,samples:rows(577)},
    {...atNY,target:'Mars',hours:6,minutes:30},x=>targetTrack(site(x.place),sky.target(x.target),parseInstant(x.at),x.hours,x.minutes));
  add('separation','Sky','Compute the apparent angular separation of two bodies for an observer, including lunar parallax.',
    {...now,first:target,second:target}, {},{angleDeg:real,first:rec,second:rec},
    {...atNY,first:'Moon',second:'Jupiter'},x=>{const t=parseInstant(x.at),p=site(x.place),a=sky.target(x.first),b=sky.target(x.second);
      return {angleDeg:round(separation(horizontal(t,p,a.equ(t)),horizontal(t,p,b.equ(t))),5),
        first:formatPosition(t,p,a),second:formatPosition(t,p,b)};});
  add('observe','Sky','Find intervals and peak viewing direction for a target, constrained by twilight, altitude and lunar separation.',
    {...on,target},visOpt,{target:str,qualifiedMinutes:real,windows:rows(),reason:nullable(str)},
    {...pickTarget,minAltitude:15,minMoonAngle:30},x=>observing(site(x.place),x.date,sky.target(x.target),x));
  add('best_night','Sky','Rank consecutive nights by their longest continuous observing window and total qualifying time.',
    {...on,days:S.int(1,31)},{target,...visOpt},{bestDate:nullable(str),dates:rows(31)},
    {...pickTarget,days:7},x=>{
      demand(x.target || (x.minMoonAngle===undefined && x.minAltitude===undefined),'MISSING_TARGET','Name a target for target-specific criteria.');
      return compareNights(site(x.place),x.date,x.days,x.target?sky.target(x.target):null,x);
    });

  add('route_geojson','Exports','Export an interpolated great-circle GeoJSON route, cutting crossings at the antimeridian.',
    {places:pathSpec(2,40)}, {},{file:fileOut,segments:integer},
    {places:pacific},async x=>{const collection=routeGeoJSON(resolvePath(x)),g=collection.features[0].geometry;
      return {segments:g.type==='LineString'?1:g.coordinates.length,
        file:await artifact('field-route.geojson','application/geo+json',JSON.stringify(collection))};});
  add('route_map','Exports','Draw a daylight-shaded SVG world map with itinerary, numbered stops and local clocks.',
    {places:pathSpec(2,24),at:instant}, {},{file:fileOut},
    {places:pacific,at:jan},async x=>({file:await artifact('field-route.svg','image/svg+xml',worldSvg(earth,x.places.map(site),parseInstant(x.at)))}));
  add('star_chart','Exports','Draw an overhead SVG chart with compass directions, altitude rings and named celestial targets.',
    now,{target,...skyline},{file:fileOut},
    {...atNY,target:'Sirius'},async x=>({file:await artifact('field-sky.svg','image/svg+xml',
      skySvg(sky,site(x.place),parseInstant(x.at),{focus:x.target,maxMagnitude:x.maxMagnitude}))}));
  add('calendar','Exports','Create an offline calendar file for blue or golden light, dark sky or observing a target. Sends no invitations.',
    {...on,mode:S.pick('golden','blue','dark','target')},{target,minAltitude,sunBelow},
    {events:S.list({type:'array'},1,128),file:fileOut},
    {place:'Paris, FR',date:'2026-06-15',mode:'golden'},x=>calendarPlan(sky,site(x.place),x));
  add('field_guide','Exports','Create a self-contained printable HTML field guide with daylight, Moon, dark windows and a local sky chart.',
    on,{target,...timeOpt},{file:fileOut,at:str},
    {...pickTarget,time:'22:00'},async x=>{const p=site(x.place),ms=moment(p,x);
      return {at:iso(ms),file:await artifact('field-guide-'+x.date+'.html','text/html',reportHtml(sky,p,x.date,ms,x.target))};});
  return byName;
}
