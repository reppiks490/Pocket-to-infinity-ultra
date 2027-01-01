// Pure ECMAScript exact synthetic score diagnostic. No network, DOM or dispatch.
function gcd(a,b){while(b!==0n){[a,b]=[b,a%b]}return a<0n?-a:a}
export function rational(n,d){if(typeof n!=='bigint'||typeof d!=='bigint'||d<=0n)throw new RangeError('rational');const g=gcd(n,d);return [n/g,d/g]}
export function fractionText(n,d){const [a,b]=rational(n,d);return b===1n?String(a):a+'/'+b}
export function threshold(t){
 if(typeof t!=='string'||t.trim()!==t||!/^(?:0|[1-9][0-9]{0,2})(?:\.[0-9]{1,12})?$/.test(t))throw new RangeError('threshold');
 const [i,f='']=t.split('.');const d=10n**BigInt(f.length),n=BigInt(i+f);
 if(n>100n*d)throw new RangeError('threshold');
 return rational(n,d);
}
export function policy(places,mode){
 if(!Number.isInteger(places)||places<0||places>6||!['half_even','half_up'].includes(mode))throw new RangeError('display policy');
}
export function summarizeRatio(n,d,t,places,mode){
 if(typeof n!=='bigint'||typeof d!=='bigint'||n<0n||d<=0n||n>d)throw new RangeError('score ratio');
 const [tn,td]=threshold(t);policy(places,mode);
 const scale=10n**BigInt(places),num=n*100n;
 let q=num*scale/d,r=num*scale%d;
 if(r*2n>d||(r*2n===d&&(mode==='half_up'||q%2n===1n)))q++;
 let display=String(q).padStart(places+1,'0');if(places)display=display.slice(0,-places)+'.'+display.slice(-places);
 const exact=num*td>=tn*d,rounded=q*td>=tn*scale;
 return {percent_exact:fractionText(num,d),threshold_exact:fractionText(tn,td),display_percent:display,meets_exact:exact,meets_display:rounded,rounding_changes_threshold:exact!==rounded,mode,places};
}
export function evaluateScore(a){
 if(a===null||typeof a!=='object'||Array.isArray(a)||Object.keys(a).sort().join(',')!=='earned,maximum,mode,places,threshold_percent')throw new RangeError('score schema');
 const {earned:e,maximum:m,threshold_percent:t,places,mode}=a;
 if(!Number.isSafeInteger(e)||!Number.isSafeInteger(m)||e<0||m<=0||e>m||m>1e12)throw new RangeError('point bounds');
 return summarizeRatio(BigInt(e),BigInt(m),t,places,mode);
}
