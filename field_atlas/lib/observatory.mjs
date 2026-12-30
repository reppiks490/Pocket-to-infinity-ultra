/* Derived catalog rows remain CC BY-SA 4.0. See data/SOURCES.md.
 * Stars carry tangent-plane proper motion for sky planning. Deep-sky
 * coordinates are treated as inertial. No radial velocity or refraction. */
import {D,DAY,mod,clamp,fold,round,iso,demand} from './core.mjs';
import {vector,fromVector,add,scale,dot} from './geometry.mjs';
import {precess,horizontal,sidereal,formatPosition,compass} from './sky.mjs';

const groups={G:'galaxy',GPair:'galaxy',GTrpl:'galaxy',GGroup:'galaxy',GCl:'cluster',OCl:'cluster',
  'Cl+N':'cluster','*Ass':'cluster',PN:'nebula',Neb:'nebula',HII:'nebula',RfN:'nebula',EmN:'nebula',DrkN:'nebula',SNR:'remnant'};
const century=ms=>((ms-Date.UTC(2000,0,1,12))/DAY+69.184/86400)/36525;
const xyz=(ra,dec)=>vector({lat:dec,lon:ra});
const key=text=>fold(text).replace(/^(messier|m|hip|hr|hyg|ngc|ic|mel)\s*0*(\d+)\s*([a-z]?)$/u,
  (_,catalog,num,suffix)=>(catalog==='messier'?'m':catalog)+num+suffix);
const identifiers=/^(m|hip|hr|hyg|ngc|ic|mel)\d+[a-z]?$/;
const byName=(a,b)=>a.name<b.name?-1:a.name>b.name?1:0;
const byLight=(a,b)=>(a.mag??100)-(b.mag??100)||byName(a,b);

export function movingStar(ra,dec,pmEast,pmNorth,t) {
  // Catalog pmRA is mu_alpha * cos(delta). Moving in the vector basis
  // avoids dividing by zero near a celestial pole.
  const a=ra*D,d=dec*D,f=D*t*100/3600000;
  const east=[-Math.sin(a),Math.cos(a),0];
  const north=[-Math.sin(d)*Math.cos(a),-Math.sin(d)*Math.sin(a),Math.cos(d)];
  const dir=fromVector(add(xyz(ra,dec),add(scale(east,f*pmEast),scale(north,f*pmNorth))));
  return precess(dir.lon,dir.lat,t);
}

function describe(row) {
  const {name,label,category,ra,dec,constellation,mag}=row;
  return {name,label,category,constellation,raJ2000Deg:ra,decJ2000Deg:dec,magnitudeV:mag,
    ...(category==='star'?{hyg:row.hyg,hip:row.hip,hr:row.hr,designation:row.designation,
      spectralType:row.spectral,colorIndex:row.color,distanceParsec:row.pc,
      motionMasPerYear:{east:row.pmEast,north:row.pmNorth}}:
    {catalog:row.catalog,messier:row.messier,type:row.type,magnitudeB:row.blue,aliases:row.aliases,
      majorArcmin:row.major,minorArcmin:row.minor,positionAngleDeg:row.pa})};
}

export function extendSky(base,data) {
  demand(data?.bright?.length===8920 && data?.objects?.length===12164,'CATALOG','Restore both pinned observatory catalogs.');
  const credit={attribution:data.attribution,license:data.license,sources:data.sources};
  let database;
  const known=new Map();
  for(const s of base.items) for(const v of [s.name,s.ascii]) if(v) known.set(key(v),s);
  function catalog() {
    if(database) return database;
    const records=[],aliases=new Map(),common=[];
    function index(item,labels) {
      records.push(item);
      const keys=new Set(labels.filter(Boolean).map(key).filter(Boolean));
      for(const k of keys) {
        if(!aliases.has(k)) aliases.set(k,[]);
        aliases.get(k).push(item);
      }
      item.terms=[...keys].join(' | ');
    }
    for(const [id,hip,hr,designation,proper,con,ra,dec,mag,color,spectral,pc,pmEast,pmNorth] of data.bright) {
      const name='HYG '+id;
      index({name,hyg:id,hip,hr,designation,label:proper||designation||name,category:'star',kind:'star',
        constellation:con,ra,dec,mag,color,spectral,pc,pmEast,pmNorth,band:'V',catalogSource:true,
        equ:ms=>movingStar(ra,dec,pmEast,pmNorth,century(ms))},
        [name,hip&&'HIP '+hip,hr&&'HR '+hr,proper,designation]);
    }
    for(const [id,m,type,con,ra,dec,mag,blue,major,minor,pa,extra] of data.objects) {
      const name=m?'M'+m:id, names=extra?extra.split(',').map(s=>s.trim()).filter(Boolean):[];
      index({name,catalog:id,messier:m,type,category:groups[type]??'other',kind:'deep',constellation:con,ra,dec,
        mag,blue,major,minor,pa,label:names[0]||name,aliases:names,catalogSource:true,
        equ:ms=>precess(ra,dec,century(ms))},[name,id,...names]);
    }
    for(const [k,rows] of aliases) if(k.length>=4 && !known.has(k) && !identifiers.test(k) && rows.length===1 &&
      (rows[0].kind==='deep' || key(rows[0].label)===k)) common.push([k,rows[0]]);
    database={records,aliases,common};
    return database;
  }
  function resolveCatalog(q) {
    const k=key(q);
    demand(k!=='m102','DISPUTED','M102 has a disputed identification. Choose a specific NGC or IC number.');
    const matches=catalog().aliases.get(k)??[];
    demand(matches.length<=1,'TARGET_AMBIGUOUS','Several objects share this name. Use a catalog ID.',
      {candidates:matches.slice(0,8).map(s=>s.name)});
    return matches[0];
  }
  function target(q) {
    const body=known.get(key(q))??resolveCatalog(q);
    demand(body,'TARGET','Use a named star, planet, Moon, Sun or an exact catalog ID. Try M31, NGC 224 or HIP 32349.');
    return body;
  }
  function mentions(text) {
    const t=' '+fold(text)+' ', result=new Map();
    const put=s=>{if(s) result.set(s.name,s);};
    const ids=[...t.matchAll(/\b(?:messier|m|ngc|ic|hip|hr|hyg|mel)\s*\d{1,7}[a-z]?\b/g)];
    for(const m of ids) put(resolveCatalog(m[0]));
    let rest=t;
    for(const [k,s] of catalog().common) if(rest.includes(' '+k+' ')) {
      put(s);rest=rest.replaceAll(' '+k+' ',' ');
    }
    for(const [k,s] of known) if(rest.includes(' '+k+' ')) put(s);
    return [...result.values()];
  }
  function matches(row,{category='any',constellation='',maxMagnitude,messierOnly=false}) {
    return (category==='any' || category===row.category || (category==='deep' && row.kind==='deep')) &&
      (!constellation || row.constellation.toLowerCase()===constellation.toLowerCase()) &&
      (maxMagnitude===undefined || row.mag!==null && row.mag<=maxMagnitude) &&
      (!messierOnly || !!row.messier);
  }
  function search({query='',limit=12,...opts}) {
    const q=key(query),db=catalog();
    if(q==='m102') resolveCatalog(q);
    const exact=db.aliases.get(q);
    const candidates=exact??(identifiers.test(q)?[]:db.records);
    const found=candidates.filter(row=>matches(row,opts) && (!q || exact || row.terms.includes(q)));
    found.sort(byLight);
    return {matches:found.length,objects:found.slice(0,limit).map(describe),credit};
  }
  function visible(ms,p,{minAltitude=20,maxMagnitude=7,limit=12,category='deep',...opts}={}) {
    const seen=[];
    for(const row of catalog().records) {
      if(!matches(row,{category,maxMagnitude,...opts})) continue;
      const {alt,az}=horizontal(ms,p,row.equ(ms));
      if(alt<minAltitude) continue;
      seen.push({name:row.name,label:row.label,category:row.category,constellation:row.constellation,magnitudeV:row.mag,
        altitudeDeg:round(alt),azimuthDeg:az===null?null:mod(round(az)),direction:compass(az)});
    }
    seen.sort((a,b)=>a.magnitudeV-b.magnitudeV||b.altitudeDeg-a.altitudeDeg||byName(a,b));
    const sun=horizontal(ms,p,target('Sun').equ(ms));
    return {place:p,utc:iso(ms),sunAltitudeDeg:round(sun.alt),dark:sun.alt< -18,matches:seen.length,
      objects:seen.slice(0,limit),note:'Geometric only. Moonlight, weather and surface brightness affect visibility.',credit};
  }
  function identify(ms,p,{altitudeDeg,azimuthDeg,radiusDeg=3,maxMagnitude=6.5,limit=8,category='any'}) {
    demand(Math.abs(p.lat)<90,'POLE','Azimuth is undefined at a geographic pole.');
    const a=altitudeDeg*D,z=azimuthDeg*D,b=p.lat*D;
    const north=Math.cos(a)*Math.cos(z),east=Math.cos(a)*Math.sin(z),up=Math.sin(a);
    const lst=mod(sidereal(ms)+p.lon),x=up*Math.cos(b)-north*Math.sin(b);
    const ra=mod(lst+Math.atan2(east,x)/D),dec=Math.asin(clamp(north*Math.cos(b)+up*Math.sin(b)))/D;
    const dir=xyz(ra,dec),threshold=Math.cos(radiusDeg*D),hits=[];
    function test(s,equ) {
      const value=dot(dir,xyz(equ.ra,equ.dec));
      if(value<threshold-1e-14) return;
      hits.push({name:s.name,label:s.label??s.name,category:s.category??s.kind,magnitudeV:s.mag??null,
        distanceDeg:round(Math.acos(clamp(value))/D,5),...formatPosition(ms,p,s)});
    }
    for(const s of catalog().records) if(matches(s,{maxMagnitude,category})) test(s,s.equ(ms));
    if(category==='any') for(const s of base.items) if(s.kind!=='star')
      test(s,horizontal(ms,p,s.equ(ms)));
    hits.sort((a,b)=>a.distanceDeg-b.distanceDeg||byName(a,b));
    return {utc:iso(ms),rightAscensionDeg:round(ra,5),declinationDeg:round(dec,5),matches:hits.length,
      candidates:hits.slice(0,limit),note:'Closest catalog directions, not a positive identification. Avoid direct solar viewing.',credit};
  }
  return {...base,target,mentions,credit,catalogSearch:search,visible,identify,records:()=>catalog().records};
}
