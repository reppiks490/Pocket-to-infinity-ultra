const arities=Object.freeze({"sheet.sln": [3], "sheet.syd": [4], "sheet.ddb": [4, 5], "sheet.effect": [2], "sheet.nominal": [2], "sheet.rri": [3], "sheet.fvschedule": [2], "sheet.pduration": [3], "sheet.npv": [2, 5]});
  function selectedSheetMath(name,a) {
    const valid=(c)=>{if(!c)throw Error("Invalid bounded spreadsheet arithmetic");};
    const number=v=>typeof v==="number"&&Number.isFinite(v)&&Math.abs(v)<=1e12;
    const int=(v,lo,hi)=>Number.isInteger(v)&&v>=lo&&v<=hi;
    const rate=v=>number(v)&&v>=0&&v<=1;
    const logRatio=(fv,pv)=>Math.abs(fv-pv)<=pv/2?Math.log1p((fv-pv)/pv):Math.log(fv)-Math.log(pv);
    let value;
    switch(name){
      case "SLN":case "SYD":case "DDB":{
        const [cost,salvage,life,period,factor=2]=a;
        valid(a.every(number)&&cost>=salvage&&salvage>=0&&int(life,1,1200));
        if(name==="SLN"){value=(cost-salvage)/life;break;}
        valid(int(period,1,life));
        if(name==="SYD"){value=(cost-salvage)*2*(life-period+1)/(life*(life+1));break;}
        valid(factor>0&&factor<=3);
        let book=cost;
        value=0;
        for(let k=0;k<period;k++){value=Math.max(0,Math.min(book-salvage,book*factor/life));book-=value;}
        break;
      }
      case "EFFECT":case "NOMINAL":{
        const [r,n]=a;valid(rate(r)&&r>0&&int(n,1,365));
        value=name==="EFFECT"?Math.expm1(n*Math.log1p(r/n)):n*Math.expm1(Math.log1p(r)/n);break;
      }
      case "RRI":{
        const [n,pv,fv]=a;valid(int(n,1,1200)&&number(pv)&&number(fv)&&pv>0&&fv>0);
        value=Math.expm1(logRatio(fv,pv)/n);break;
      }
      case "FVSCHEDULE":{
        const [principal,rates]=a;valid(number(principal)&&Array.isArray(rates)&&rates.length>=1&&rates.length<=64&&rates.every(rate));
        value=principal;for(const r of rates)value*=1+r;break;
      }
      case "PDURATION":{
        const [r,pv,fv]=a;valid(rate(r)&&r>0&&number(pv)&&number(fv)&&pv>0&&fv>=pv);
        value=logRatio(fv,pv)/Math.log1p(r);break;
      }
      case "NPV":{
        const r=a[0],values=a.length===2?(Array.isArray(a[1])?a[1]:[a[1]]):a.slice(1);
        valid(rate(r)&&values.length>=1&&values.length<=64&&values.every(number));
        value=values.reduce((sum,v,i)=>sum+v/((1+r)**(i+1)),0);break;
      }
      default:throw Error("Unknown selected spreadsheet formula");
    }
    valid(Number.isFinite(value));
    return value;
  }


export const toolNames=Object.freeze(Object.keys(arities));
export function computeSheet(name, input){
 if(!Object.hasOwn(arities,name)||!input||typeof input!=='object'||Array.isArray(input)||Object.keys(input).length!==1||!Object.hasOwn(input,'args')||!Array.isArray(input.args)||!arities[name].includes(input.args.length)||new TextEncoder().encode(JSON.stringify(input)).length>8100)throw Error('Invalid bounded spreadsheet arguments');
 const a=input.args;
 const number=v=>typeof v==='number'&&Number.isFinite(v)&&Math.abs(v)<=1e12;
 const numericArray=v=>Array.isArray(v)&&v.length>=1&&v.length<=64&&v.every(number);
 const formula=name.slice(6).toUpperCase();
 if(formula==='FVSCHEDULE'){if(!number(a[0])||!numericArray(a[1]))throw Error('Invalid numeric schedule');}
 else if(formula==='NPV'&&a.length===2&&Array.isArray(a[1])){if(!number(a[0])||!numericArray(a[1]))throw Error('Invalid numeric flows');}
 else if(!a.every(number))throw Error('Numeric arguments only');
 return {formula,value:selectedSheetMath(formula,a)};
}
