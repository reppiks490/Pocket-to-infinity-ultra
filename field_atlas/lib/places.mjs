import {D,R,clamp,round,wrap,fold,demand,validate,location} from './core.mjs';

const aliases = new Map([
  [5128581,['New York','NYC']],
  [1850147,['東京','東京都','Tokyo']], [2643743,['Londres','伦敦','ロンドン']],
  [2988507,['巴黎','パリ','París']], [2950159,['Berlín','柏林']],
  [3448439,['Sao Paulo']], [4164138,['Miami FL']], [4887398,['Chicago IL']],
  [1796236,['上海','上海市']], [1816670,['北京市','北京']], [524901,['Москва']],
  [1835848,['서울','서울특별시']], [1275339,['Bombay','मुंबई']], [1819729,['香港']],
  [5368361,['Los Angeles CA']], [6167865,['Toronto ON']], [2147714,['Sydney NSW']],
  [292223,['دبي']], [360630,['القاهرة']], [264371,['Athens','Αθήνα']]
]);

export function haversine(a,b) {
  const h = Math.sin((b.lat-a.lat)*D/2)**2 + Math.cos(a.lat*D)*Math.cos(b.lat*D)*
    Math.sin(wrap(b.lon-a.lon)*D/2)**2;
  return 2*R*Math.asin(Math.sqrt(clamp(h,0,1)));
}

function countryIndex(countries) {
  const index = new Map([['uk','GB'],['united states of america','US'],['uae','AE'],['czech republic','CZ']]);
  for (const [cc, r] of Object.entries(countries))
    for (const k of [cc,r[0],r[6]]) if (k) index.set(fold(k),cc);
  return index;
}

export function makePlaces({cities,countries,regions,zones}) {
  const ids = new Map();
  const byName = new Map();
  const ccIndex = countryIndex(countries);
  const names = cities.map((r,i) => {
    ids.set(r[0], i);
    const keys = [...new Set([r[1],r[9],...r[10],...(aliases.get(r[0]) || [])].filter(Boolean).map(fold).filter(Boolean))];
    for (const k of keys) {
      if (!byName.has(k)) byName.set(k,[]);
      byName.get(k).push(i);
    }
    return keys;
  });
  const point = r => ({lat:r[4]/1e5,lon:r[5]/1e5});
  const region = r => regions[r[2]+'.'+r[3]] || '';
  const describe = r => ({id:r[0],name:r[1],country:r[2],countryName:countries[r[2]][0],regionCode:r[3],
    region:region(r), ...point(r),zone:zones[r[6]],population:r[7],feature:r[8]});
  function countryCode(text) {
    const result = ccIndex.get(fold(text));
    demand(result,'COUNTRY','Use a country name or a two- or three-letter country code.');
    return result;
  }
  function country(text) {
    const code = countryCode(text);
    const [name,capital,continent,currency,languages,neighbors,alpha3] = countries[code];
    const indexed = cities.filter(r => r[2]===code);
    return {code,alpha3,name,capital,continent,currency,languages:languages.split(',').filter(Boolean),
      neighbors:neighbors.split(',').filter(Boolean),indexedPlaces:indexed.length,
      indexedZones:[...new Set(indexed.map(r=>zones[r[6]]))].sort(),largest:indexed.slice(0,8).map(describe)};
  }
  function parse(text, cc) {
    const parts = text.split(',').map(fold);
    demand(parts.length <= 3 && parts.every(Boolean),'PLACE','Use a place, optionally followed by region and country.');
    const [query, middle='', last=''] = parts;
    const code = last ? countryCode(last) : (ccIndex.get(middle) || null);
    const reg = last || !code ? middle : '';
    const filter = cc ? countryCode(cc) : null;
    demand(!filter || !code || code === filter, 'COUNTRY','Country filters disagree.');
    return {query,code:code || filter,reg};
  }
  function ok(r,q) {
    return (!q.code || q.code===r[2]) && (!q.reg || q.reg === fold(r[3]) || q.reg === fold(region(r)));
  }
  function find(text, {country:cc,limit=8,exact=false} = {}) {
    const q=parse(text,cc);
    const exactIds = (byName.get(q.query)||[]).filter(i => ok(cities[i],q));
    const hits = exactIds.slice(0,limit).map(i => ({...describe(cities[i]),match:'exact'}));
    if (exact || hits.length===limit) return {hits,exactCount:exactIds.length};
    const skip = new Set(exactIds), prefix=[], inside=[];
    for (let i=0;i<cities.length;i++) {
      if (skip.has(i) || !ok(cities[i],q)) continue;
      const list = names[i];
      if (list.some(s=>s.startsWith(q.query))) prefix.push(i);
      else if (inside.length<limit && q.query.length>=3 && list.some(s=>s.includes(' '+q.query))) inside.push(i);
      if (prefix.length + hits.length >= limit) break;
    }
    for (const i of prefix.concat(inside).slice(0,limit-hits.length))
      hits.push({...describe(cities[i]),match:prefix.includes(i)?'prefix':'word'});
    return {hits,exactCount:exactIds.length};
  }
  function resolve(item) {
    validate(location,item,'place');
    if (typeof item === 'object') return {name:item.name || round(item.lat,5)+', '+round(item.lon,5),
      lat:item.lat,lon:item.lon,zone:item.zone ?? 'UTC',zoneSource:item.zone?'provided':'UTC default'};
    if (typeof item === 'number') {
      demand(ids.has(item),'PLACE_NOT_FOUND','No such ID in this edition. Search by name or provide coordinates.');
      return describe(cities[ids.get(item)]);
    }
    const {hits,exactCount} = find(item,{exact:true});
    if (!exactCount) {
      const suggested = find(item,{limit:5}).hits;
      demand(false,'PLACE_NOT_FOUND','No exact match. Choose a search result by ID or supply coordinates.',{choices:suggested});
    }
    demand(exactCount === 1,'AMBIGUOUS_PLACE','Choose a GeoNames ID or add region and country.',{choices:hits,count:exactCount});
    const {match,...p}=hits[0];
    return p;
  }
  function nearby(center,{radiusKm=20100,limit=8,country:cc,minPopulation=0}={}) {
    const code=cc?countryCode(cc):null;
    const range = radiusKm/(R*D);
    const matches=[];
    for (const r of cities) {
      if ((code && r[2]!==code) || r[7]<minPopulation || Math.abs(r[4]/1e5-center.lat)>range) continue;
      const km=haversine(center,point(r));
      if (km <= radiusKm + 1e-9) matches.push([km,r]);
    }
    matches.sort((a,b)=>a[0]-b[0] || a[1][0]-b[1][0]);
    return {center,within:matches.length,places:matches.slice(0,limit).map(([km,r])=>({...describe(r),km:round(km,3)}))};
  }
  function bounds({south,west,north,east,limit=10,minPopulation=0}) {
    demand(south<north && east!==west, 'BBOX','Use south < north and distinct longitudes.');
    const places=[];
    let within=0;
    for (const r of cities) {
      if (r[7]<minPopulation) continue;
      const {lat,lon}=point(r);
      if (lat>=south && lat<=north && (west<=east ? lon>=west && lon<=east : lon>=west || lon<=east)) {
        within++;
        if (places.length<limit) places.push(describe(r));
      }
    }
    return {crossesDateLine:west>east,within,places};
  }
  return {find,resolve,country,nearby,bounds,point,describe,cities};
}
