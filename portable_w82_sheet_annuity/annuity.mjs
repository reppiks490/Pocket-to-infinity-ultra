  // Fixed passive numeric operations; no account access or recommendations.
  function selectedAnnuity(name,a) {
    const valid=c=>{if(!c)throw Error("Invalid bounded annuity arithmetic");};
    const num=v=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e12;
    const rate=v=>num(v)&&(v===0||v>=1e-14)&&v<=1;
    const integer=(v,lo,hi)=>Number.isInteger(v)&&v>=lo&&v<=hi;
    const timing=v=>v===0||v===1;
    const log=r=>Math.log1p(r);
    const discount=(r,n)=>Math.exp(-n*log(r));
    const pvann=(r,n)=>r===0?n:-Math.expm1(-n*log(r))/r;
    const fvann=(r,n)=>r===0?n:Math.expm1(n*log(r))/r;
    const payment=(r,n,pv,fv,due)=>-(pv+fv*discount(r,n))/(pvann(r,n)*(1+r*due));
    const interest=(r,k,n,pv,fv,due,pay)=>{
      if(r===0||(due===1&&k===1))return 0;
      const rem=n-k+1;
      const before=-pay*pvann(r,rem)*(1+r*due)-fv*discount(r,rem);
      return -before*r/(1+r*due);
    };
    let value;
    if(name==="MIRR"){
      const [flows,fr,rr]=a;
      valid(Array.isArray(flows)&&flows.length>=2&&flows.length<=64&&flows.every(num)&&flows.some(x=>x<0)&&flows.some(x=>x>0)&&rate(fr)&&rate(rr));
      let pos=0,neg=0;
      for(let j=0;j<flows.length;j++){if(flows[j]>0)pos+=flows[j]*Math.exp((flows.length-1-j)*log(rr));else if(flows[j]<0)neg+=-flows[j]*discount(fr,j);}
      valid(pos>0&&neg>0);
      value=Math.expm1((Math.log(pos)-Math.log(neg))/(flows.length-1));
    }else{
      valid(a.every(num)&&rate(a[0]));
      const r=a[0];
      if(name==="NPER"){
        const [,pmt,pv,fv=0,due=0]=a;valid(timing(due));
        if(r===0){valid(pmt!==0);value=-(pv+fv)/pmt;}
        else{const denom=pv*r+pmt*(1+r*due);valid(denom!==0);const delta=-(pv+fv)*r/denom;valid(delta>-1);value=Math.log1p(delta)/log(r);}
        valid(value>0&&value<=1200+1e-9);
      }else if(name==="FV"||name==="PV"||name==="PMT"){
        const [,n,x,y=0,due=0]=a;valid(integer(n,1,1200)&&timing(due));
        if(name==="FV")value=-(y*Math.exp(n*log(r))+x*fvann(r,n)*(1+r*due));
        else if(name==="PV")value=-(y*discount(r,n)+x*pvann(r,n)*(1+r*due));
        else value=payment(r,n,x,y,due);
      }else if(name==="IPMT"||name==="PPMT"){
        const [,k,n,pv,fv=0,due=0]=a;valid(integer(n,1,1200)&&integer(k,1,n)&&timing(due));
        const pay=payment(r,n,pv,fv,due),iv=interest(r,k,n,pv,fv,due,pay);
        value=name==="IPMT"?iv:pay-iv;
      }else if(name==="CUMIPMT"||name==="CUMPRINC"){
        const [,n,pv,start,end,due]=a;valid(integer(n,1,1200)&&pv>0&&integer(start,1,n)&&integer(end,start,n)&&timing(due));
        const pay=payment(r,n,pv,0,due);
        let sum=0;
        for(let k=start;k<=end;k++){const iv=interest(r,k,n,pv,0,due,pay);sum+=name==="CUMIPMT"?iv:pay-iv;}
        value=sum;
      }else throw Error("Unknown passive annuity formula");
    }
    valid(Number.isFinite(value));
    return value;
  }


const arities={"CUMIPMT": [6], "CUMPRINC": [6], "FV": [3, 5], "IPMT": [6], "MIRR": [3], "NPER": [3, 4, 5], "PMT": [3, 4, 5], "PPMT": [4, 5, 6], "PV": [5]};
export function calculate(route,input){
 const name=typeof route==="string"&&route.startsWith("sheet.")?route.slice(6).toUpperCase():"";
 if(!Object.hasOwn(arities,name)||route!=="sheet."+name.toLowerCase()||!input||typeof input!=="object"||Array.isArray(input)||Object.keys(input).length!==1||!Array.isArray(input.args)||!arities[name].includes(input.args.length))throw Error("Unsupported fixed formula");
 if(new TextEncoder().encode(JSON.stringify(input)).length>8192)throw Error("Input exceeds bound");
 return {formula:name,value:selectedAnnuity(name,input.args)};
}
