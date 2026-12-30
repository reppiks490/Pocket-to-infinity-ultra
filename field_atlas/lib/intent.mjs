import {demand,fold,iso,plain,validate,S,location,date,instant} from './core.mjs';
import {pickLocal,parseInstant,local} from './time.mjs';

const hints={
  place_search:'city places cities town find search spelling locations coordinates timezone',
  country_profile:'country currency languages capital border neighbours neighbors',
  nearby:'closest nearby city nearby towns nearest places',
  place_box:'bounding box area region latitude longitude dateline',
  rendezvous:'meet halfway fair central midpoint city rendezvous',
  distance:'distance how far miles kilometers bearing direction between direct great circle',
  destination:'endpoint project go bearing starting travel',
  coordinates:'decimal coordinate parse dms minutes seconds degrees',
  to_utm:'UTM easting northing epsg project',
  from_utm:'inverse UTM easting northing zone hemisphere',
  local_frame:'east north up local survey relative offsets sensor',
  survey:'polygon area perimeter inside boundary hectares test point',
  route:'route distance itinerary stops path legs journey',
  route_map:'travel map world download plot itinerary SVG route',
  route_geojson:'GeoJSON geographic track export dateline',
  journey:'travel time fly flight depart arrival speed duration itinerary cross time zones',
  snap:'nearest point track snap project',
  corridor:'towns along places en route detour stopover',
  stop_order:'order optimize shortest round trip salesman',
  resample:'resample equal distances sample path interpolate',
  simplify:'simplify remove points trim track',
  track_stats:'activity speed elevation gain gaps GPS timing hike',
  local_clock:'clock UTC conversion convert fold gap ambiguous daylight saving',
  clock_changes:'clocks change timezone DST adjustment',
  meeting_hours:'conference working hours common overlap availability meeting call',
  daylight:'sun sunrise sunset dawn dusk noon twilight daylight duration',
  light_windows:'photo photography golden blue hour light windows sun',
  shadow:'shadow direction length shade gnomon sundial',
  light_almanac:'daily light almanac csv month daylight download spreadsheet',
  seasons:'solstice solstices equinox equinoxes seasons calendar year',
  solar_time:'apparent solar time equation correction noon meridian local',
  dial_reading:'sundial reading local clock time convert',
  sundial:'printable sundial paper solar clock shadow template',
  sun_alignment:'bearing sunset sunrise sun angle alignment landmark photography',
  solar_plane:'solar energy radiation surface tilt extraterrestrial irradiation',
  moon_day:'moon moonrise moonset lunar phase illumination',
  lunar_phases:'next full moon phases lunar quarter new moon',
  star_search:'star name magnitude IAU constellation designation',
  object_search:'catalog object Messier constellation HYG NGC IC deep sky galaxy cluster nebula Andromeda',
  visible_objects:'visible bright objects galaxies nebulae clusters Messier overhead',
  identify:'identify object star light direction nearest pointing bearing azimuth altitude',
  camera_frame:'lens camera focal length field view frame sensor crop pixels optical optics photography',
  finder_chart:'finder chart centered detail zoom telescope binoculars printable svg map',
  sky_now:'above horizon visible tonight overhead stars zenith sky planets',
  position:'position altitude azimuth compass direction locate star planet',
  target_track:'target track position altitude over time samples',
  separation:'angular separation distance between planets stars',
  dark_sky:'dark sky stargazing moonless night Milky Way',
  observe:'observe see rise when visible look target telescope watch viewing',
  best_night:'rank best night date week viewing observation',
  star_chart:'chart sky stars map SVG picture download planisphere',
  calendar:'ICS schedule export calendar golden hour viewing event',
  field_guide:'print report guide field night plan brief HTML download'
};
export function suggest(byName,text,limit=5) {
  const key=fold(text),words=[...new Set(key.split(' ').filter(w=>w.length>=2))];
  const ranks=[];
  for(const [name,entry] of byName) {
    const id=name.slice(6),keywords=fold(hints[id]??'').split(' '),d=fold(entry.descriptor.description).split(' ');
    const label=fold(id);
    let score=key===fold(name) || key===label?1000:label.length>4 && key.includes(label)?18:0;
    for(const word of words) {
      if(label.split(' ').includes(word)) score+=6;
      if(keywords.includes(word)) score+=4;
      if(d.includes(word)) score+=1;
    }
    if(score>1) ranks.push({score,name,description:entry.descriptor.description,
      needs:entry.descriptor.inputSchema.required,example:entry.example});
  }
  return ranks.sort((a,b)=>b.score-a.score || a.name.localeCompare(b.name)).slice(0,limit);
}

const contextSchema=S.obj({},{place:location,date,at:instant,time:S.text(8),fold:S.pick('earlier','later'),target:S.text(64)});
function clean(s) {return s.trim().replace(/[?!]+$/u,'').replace(/\.$/,'').trim();}
function recover(text,byName,message,needs=[]) {
  return {status:'needs_input',message,needs,suggestions:suggest(byName,text,4)};
}
export function planRequest(text,context,world,sky,byName) {
  demand(typeof text==='string' && text.trim() && text.length<=500,'REQUEST','Describe a single task in 500 characters or fewer.');
  validate(contextSchema,context,'context');
  if(/\b(?:order|publish|email|send|buy|book|bookings|pay|upload|delete|invite|post|trade|execute shell|install|connect to)\b/i.test(text))
    return {status:'unavailable',message:'Only offline calculations and local files are supported. No external action was taken.'};
  if(/\b(?:weather|cloud cover|forecast|traffic|terrain|driving directions|hotel|flight number|live data|satellite imagery|light pollution)\b/i.test(text))
    return {status:'unavailable',message:'This request needs a provider or data source outside the offline edition.'};
  let line=clean(text).replace(/^(?:please\s+)?(?:(?:can|could|would) you\s+)?(?:please\s+)?/i,'');
  const ready=(id,args)=>{
    const name='field.'+id,tool=byName.get(name);
    demand(tool,'NOT_FOUND','No such operation.');
    validate(tool.descriptor.inputSchema,args);
    return {status:'ready',name,arguments:args,permissions:['offline'],description:tool.descriptor.description};
  };
  const ask=(msg,fields)=>recover(text,byName,msg,fields);
  const resolve=value=>{
    const p=world.resolve(value);
    return p.id??value;
  };
  const exact=/^(?:field\.)?([a-z_]+)$/i.exec(line);
  if(exact && byName.has('field.'+exact[1].toLowerCase())) {
    const id=exact[1].toLowerCase(),spec=byName.get('field.'+id).descriptor.inputSchema;
    const missing=spec.required.filter(k=>context[k]===undefined);
    if(!missing.length) return ready(id,Object.fromEntries(Object.entries(context).filter(([k])=>k in spec.properties)));
    return ask('Supply the required named inputs.',missing);
  }
  let match;
  if((match=/^(?:search for|find|look up|search|lookup)\s+(?:the\s+)?(?:city|place|town|cities named)\s+(.+)$/iu.exec(line)))
    return ready('place_search',{query:clean(match[1])});
  if((match=/^(?:tell me about|country(?: profile)?|capital of|currency (?:in|of)|languages (?:in|of)|what is the capital of)\s+(.+)$/iu.exec(line)))
    return ready('country_profile',{country:clean(match[1])});
  if((match=/^(?:parse|convert)\s+(?:coordinates? )?(.+?)(?: to decimal degrees| to dms)?$/i.exec(line)) && /\d/.test(match[1]) && /[,°′]/u.test(match[1]))
    return ready('coordinates',{text:clean(match[1])});
  if((match=/^(?:(?:find|show me|list)\s+)?(?:the\s+)?(?:nearest|closest|nearby)\s+(?:places?|towns?|cities)(?:\s+(?:to|near|around))?\s+(.+?)(?:\s+within\s+(\d+(?:\.\d+)?)\s*km)?$/iu.exec(line)))
    return ready('nearby',{place:resolve(clean(match[1])),...(match[2]?{radiusKm:Number(match[2])}:{})});
  if((match=/^(?:search for|find|look up|search|lookup)\s+(?:the )?star\s+(.+)$/iu.exec(line)))
    return ready('star_search',{query:clean(match[1])});

  const dates=line.match(/\b\d{4}-\d{2}-\d{2}\b/g) || [];
  const times=line.match(/\b(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?\b/g) || [];
  if(dates.length>1 || times.length>1 || /\b(?:today|tomorrow|tonight|next week|yesterday|am|pm|noon|midnight)\b/i.test(line))
    return ask('Use one explicit local date and a 24-hour clock time.',['date','time']);
  const day=dates[0]??context.date,clock=times[0]??context.time;
  if(dates.length) line=line.replace(/(?:\s+(?:on|for))?\s*\b\d{4}-\d{2}-\d{2}\b/,'');
  if(times.length) line=line.replace(/(?:\s+(?:at|from))?\s*\b(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?\b/,'');
  line=clean(line).replace(/\s+/g,' ');
  const at=(place,defaultTime)=>{
    if(!day && !clock && context.at) {parseInstant(context.at);return context.at;}
    if(day && (clock || defaultTime)) return iso(pickLocal(day,clock||defaultTime,world.resolve(place).zone,context.fold));
    return null;
  };
  if((match=/^(.*?)(?:from|between)\s+(.+?)\s+(?:and|to)\s+(.+)$/iu.exec(line))) {
    const intent=match[1].trim();
    const route=/\b(?:route|via|tour|map|trip|geojson|stops|itinerary|journey)\b/i.test(intent);
    const distance=/\b(?:distance|between|bearing|how far|midpoint|kilometers|miles)\b/i.test(intent);
    const meeting=/\b(?:meeting|shared hours|working hours|overlap|call)\b/i.test(intent);
    if(!route && !distance && !meeting) return ask('Name the requested calculation.',['task']);
    const places=[match[2],...match[3].split(/\s+to\s+/iu)].map(s=>resolve(clean(s)));
    if(meeting) return day?ready('meeting_hours',{places,date:day}):ask('Supply the anchor date.',['date']);
    if(distance && !route && places.length===2) return ready('distance',{from:places[0],to:places[1]});
    if(/\bmap\b/i.test(intent)) {
      const when=at(places[0],'12:00');
      return when?ready('route_map',{places,at:when}):ask('A date is needed for daylight shading.',['date']);
    }
    if(/\bgeojson\b/i.test(intent)) return ready('route_geojson',{places});
    if(/\b(?:shortest|optimize|optimal)\b/i.test(intent))
      return ready('stop_order',{places,roundTrip:/round[ -]trip/i.test(intent)});
    return ready('route',{places});
  }
  if((match=/^how far is (.+?) from (.+)$/iu.exec(line)))
    return ready('distance',{from:resolve(match[1]),to:resolve(match[2])});
  if(/\bnext (?:full moon|new moon|moon phases?)\b/i.test(line)) {
    const value=day?day+'T00:00Z':context.at;
    return value?ready('lunar_phases',{at:value}):ask('Supply the date to start searching.',['date']);
  }
  const m=/^(.+)\s+(?:in|over|for|near|at|from)\s+(.+)$/iu.exec(line);
  const intent=m?m[1]:line,where=m?clean(m[2]):context.place;
  const t=fold(intent);
  let id='',body=context.target;
  if (/\b(?:finder chart|finder map|close up chart)\b/.test(t)) id='finder_chart';
  else if (/\b(?:visible|above|show|brightest|find)\b/.test(t) && /\b(?:galaxies|nebulae|clusters|deep sky objects|messier objects)\b/.test(t))
    id='visible_objects';
  else if (/\b(?:golden|blue) hour|\bphotograph|\blight windows/.test(t)) id='light_windows';
  else if(/\b(?:sunrise|sunset|dawn|dusk|twilight|daylight|sun times)\b/.test(t)) id='daylight';
  else if(/\b(?:moonrise|moonset|moon phase|moon times)\b/.test(t)) id='moon_day';
  else if(/\b(?:dark sky|darkest|moonless|stargazing)\b/.test(t)) id='dark_sky';
  else if(/\b(?:star chart|sky map|sky chart|planisphere|map the sky)\b/.test(t)) id='star_chart';
  else if(/\b(?:field guide|field report|printable guide|observing guide)\b/.test(t)) id='field_guide';
  else if(/\b(?:sky now|above the horizon|overhead|visible stars|sky view|what s visible)\b/.test(t)) id='sky_now';
  else if(/\b(?:utc|local time|clock time)\b/.test(t)) id='local_clock';
  else if(/\b(?:observe|watch|see|visible|find|locate|position|where is|altitude|azimuth)\b/.test(t)) {
    id=clock || /\b(?:position|where is|locate|altitude|azimuth)\b/.test(t)?'position':'observe';
  }
  if(['position','observe','star_chart','finder_chart','field_guide'].includes(id)) {
    const matches=sky.mentions(t);
    if (matches.length>1) return ask('Name just one target, or use field.separation.',['target']);
    body=matches[0]?.name || body;
  }
  if(!id) return ask('Choose one of the matching operations and supply explicit inputs.',['task']);
  if(!where) return ask('Name an indexed city or provide coordinates.',['place']);
  const place=resolve(where);
  if(['position','observe','finder_chart'].includes(id) && !body) return ask('Name one target, such as Jupiter, Sirius or M31.',['target']);
  if(['position','star_chart','sky_now','finder_chart','visible_objects'].includes(id)) {
    const value=at(place,['star_chart','finder_chart'].includes(id)?'22:00':null);
    if(!value) return ask('Supply local date and time or an explicit instant.',['date','time']);
    if(id==='visible_objects') return ready(id,{place,at:value,
      category:/\bgalaxies\b/.test(t)?'galaxy':/\bclusters\b/.test(t)?'cluster':/\bnebulae\b/.test(t)?'nebula':'deep',
      ...(/\bmessier\b/.test(t)?{messierOnly:true}:{})});
    return ready(id,{place,at:value,...(body && id!=='sky_now'?{target:body}:{})});
  }
  if(!day) return ask('Supply a local calendar day in YYYY-MM-DD.',['date']);
  const inputs={place,date:day};
  if (/\b(?:calendar|ics|schedule)\b/.test(t) && ['light_windows','dark_sky','observe'].includes(id)) {
    const mode=id==='light_windows'?(t.includes('blue')?'blue':'golden'):id==='dark_sky'?'dark':'target';
    return ready('calendar',{...inputs,mode,...(mode==='target'?{target:body}:{})});
  }
  if(id==='local_clock' && !clock) return ask('Specify an HH:MM time.',['time']);
  if(clock && ['field_guide','local_clock'].includes(id)) inputs.time=clock;
  if(body && ['field_guide','observe'].includes(id)) inputs.target=body;
  if(context.fold && id==='field_guide') inputs.fold=context.fold;
  return ready(id,inputs);
}
