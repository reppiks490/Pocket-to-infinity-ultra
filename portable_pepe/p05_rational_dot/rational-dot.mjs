// Bounded numerical calculation, no filesystem, network, or hardware.
export function rationalDot(input){
  const refuse=()=>{throw Error("Invalid bounded rational dot product input")};
  if(!input||typeof input!=="object"||Array.isArray(input)||Object.keys(input).sort().join(",")!=="left,right")refuse();
  const {left,right}=input;
  if(!Array.isArray(left)||!Array.isArray(right)||left.length<1||left.length>32||left.length!==right.length)refuse();
  const gcd=(a,b)=>{a=a<0n?-a:a;while(b){const t=a%b;a=b;b=t}return a};
  function parse(t){
    if(!Array.isArray(t)||t.length!==2||typeof t[0]!=="string"||typeof t[1]!=="string"||! /^(0|-?[1-9][0-9]{0,9})$/.test(t[0])||! /^[1-9][0-9]{0,9}$/.test(t[1]))refuse();
    const n=BigInt(t[0]),d=BigInt(t[1]);if(n>1000000000n||n< -1000000000n||d>1000000000n)refuse();return[n,d];
  }
  let n=0n,d=1n;
  for(let i=0;i<left.length;i++){const [a,b]=parse(left[i]),[c,e]=parse(right[i]);let x=a*c,y=b*e;const g=gcd(x,y);x/=g;y/=g;const h=gcd(d,y);n=n*(y/h)+x*(d/h);d=(d/h)*y;const k=gcd(n,d);n/=k;d/=k;}
  return{numerator:n.toString(),denominator:d.toString(),terms:left.length,scope:"EXACT_RATIONAL_DOT_PRODUCT"};
}
