const LOCALE_NUMBER_CONVENTIONS=Object.freeze({'en-US':['.',',',3,'%'],'de-DE':[',','.',3,'\u00a0%'],'fr-FR':[',','\u202f',3,'\u00a0%'],'hi-IN':['.',',',2,'%']});
function localeNumberCompute(route,a,need){
 const table=LOCALE_NUMBER_CONVENTIONS;
 const fullDigits=s=>typeof s==='string'&&/^(?:0|[1-9][0-9]*)(?![\s\S])/.test(s);
 const opts=()=>{need(typeof a.locale==='string'&&Object.hasOwn(table,a.locale)&&['decimal','percent'].includes(a.style));return table[a.locale]};
 const place=()=>{need(Number.isSafeInteger(a.places)&&a.places>=0&&a.places<=8);return a.places};
 const pow=n=>10n**BigInt(n);
 const canonical=(m,s,negative)=>{let raw=String(m).padStart(s+1,'0');if(s)raw=(raw.slice(0,-s)+'.'+raw.slice(-s)).replace(/0+$/,'').replace(/\.$/,'');return (m!==0n&&negative?'-':'')+raw};
 const group=(d,sep,secondary)=>{if(d.length<=3)return d;const chunks=[d.slice(-3)];d=d.slice(0,-3);while(d){chunks.push(d.slice(-secondary));d=d.slice(0,-secondary)}return chunks.reverse().join(sep)};
 const round=(n,den,p)=>{let x=n*pow(p);return x/den+(x%den*2n>=den?1n:0n)};
 const render=(m,p,negative,loc,grouped)=>{let raw=String(m).padStart(p+1,'0'),whole=p?raw.slice(0,-p):raw,frac=p?raw.slice(-p):'';return (m!==0n&&negative?'-':'')+(grouped?group(whole,loc[1],loc[2]):whole)+(p?loc[0]+frac:'')};
 if(route==='locale.decimal_format'){
  const loc=opts(),p=place(),v=a.value;
  need(typeof v==='string'&&/^-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,12})?(?![\s\S])/.test(v)&&typeof a.grouping==='boolean');
  const negative=v.startsWith('-'),parts=(negative?v.slice(1):v).split('.'),frac=parts[1]??'',percent=a.style==='percent',q=round(BigInt(parts[0]+frac)*(percent?100n:1n),pow(frac.length),p);
  return {formatted:render(q,p,negative,loc,a.grouping)+(percent?loc[3]:''),rounded_value:canonical(q,p+(percent?2:0),negative),rounding:'half_away_from_zero',locale:a.locale,style:a.style};
 }
 if(route==='locale.decimal_parse'){
  const loc=opts();let v=a.text;
  need(typeof v==='string'&&v.length>=1&&v.length<=96);
  const percent=a.style==='percent';if(percent){need(v.endsWith(loc[3]));v=v.slice(0,-loc[3].length)}
  const negative=v.startsWith('-');if(negative)v=v.slice(1);
  const parts=v.split(loc[0]);need(parts.length<=2);const whole=parts[0],frac=parts[1]??'',digits=whole.split(loc[1]).join('');
  need(fullDigits(digits)&&digits.length<=27&&(parts.length===1||/^[0-9]{1,12}(?![\s\S])/.test(frac)));
  need(whole===digits||whole===group(digits,loc[1],loc[2]));
  return {value:canonical(BigInt(digits+frac),frac.length+(percent?2:0),negative),grouped:whole!==digits,locale:a.locale,style:a.style};
 }
 if(route==='locale.byte_size'){
  const p=place();need(fullDigits(a.bytes)&&a.bytes.length<=24&&typeof a.locale==='string'&&Object.hasOwn(table,a.locale)&&['SI','IEC'].includes(a.system));
  const base=a.system==='SI'?1000n:1024n,units=a.system==='SI'?['B','kB','MB','GB','TB','PB','EB','ZB','YB']:['B','KiB','MiB','GiB','TiB','PiB','EiB','ZiB','YiB'],n=BigInt(a.bytes);
  let i=0,den=1n;while(i+1<units.length&&n>=den*base){i++;den*=base}
  let q=round(n,den,p);if(q>=base*pow(p)&&i+1<units.length){i++;den*=base;q=round(n,den,p)}
  return {formatted:render(q,p,false,table[a.locale],true)+' '+units[i],unit:units[i],scaled_value:canonical(q,p,false),bytes_exact:a.bytes,system:a.system};
 }
 need(false);
}
const fields=Object.freeze({'locale.decimal_format':['value','locale','style','places','grouping'],'locale.decimal_parse':['text','locale','style'],'locale.byte_size':['bytes','locale','system','places']});
export function compute(route,args){
 const need=x=>{if(!x)throw new Error('Invalid exact locale number')};
 need(Object.hasOwn(fields,route)&&args&&typeof args==='object'&&!Array.isArray(args)&&Object.keys(args).length===fields[route].length&&fields[route].every(x=>Object.hasOwn(args,x)));
 return localeNumberCompute(route,args,need);
}
