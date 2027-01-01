/* Shared by the local Node and browser Worker adapters. Receives JSON data. */
"use strict";
globalThis.PocketSheet = (() => {
  const encoder = new TextEncoder();
  const byteSize = s => encoder.encode(s).length;

  function validateCell(value, depth, state) {
    state.count += 1;
    if (state.count > 768) throw Error("Limit 768 cells and ranges combined");
    if (value === null) return;
    if (Array.isArray(value)) {
      if (depth >= 2 || value.length > 64) throw Error("Cell range exceeds 2 dimensions or 64 entries per axis");
      value.forEach(cell => validateCell(cell, depth + 1, state));
    } else if (typeof value === "string") {
      if ([...value].length > 256 || !value.isWellFormed()) throw Error("Invalid text cell");
    } else if (typeof value !== "boolean" && !(typeof value === "number" && Number.isFinite(value) && Math.abs(value) <= 1e12)) {
      throw Error("Expected text, boolean, finite bounded number or cell range");
    }
  }

  function magnitude(value, maximum) {
    if (Array.isArray(value)) {
      value.forEach(cell => magnitude(cell, maximum));
    } else if (!Number.isFinite(Number(value)) || Math.abs(Number(value)) > maximum) {
      throw Error("Input exceeds this formula's iteration or output-size limit");
    }
  }

  // Functions which iterate, allocate output, or scale runtime by numeric input.
  function checkCost(name, a) {
    if (/^BESSEL[IJKY]$/.test(name)) magnitude(a, 256);
    if (/^(BINOM\.|HYPGEOM\.|NEGBINOM\.|POISSON\.)/.test(name)) magnitude(a, 512);
    if (/^(FACT|FACTDOUBLE|MULTINOMIAL|COMBIN|COMBINA|PERMUT|PERMUTATIONA)$/.test(name)) magnitude(a, 170);
    if (name === "GCD" || name === "LCM") magnitude(a, 1000000);
    if (name.startsWith("WORKDAY")) magnitude(a[1], 2000);
    if (name === "EXPAND") a.slice(1, 3).forEach(size => magnitude(size, 64));
    if (name === "MUNIT") magnitude(a, 32);
    if (name === "ROMAN") magnitude(a, 3999);
    if (name === "BASE" && a.length > 2) magnitude(a[2], 128);
    if (name === "REPT" && a.length > 1) magnitude(a[1], 64);
    if (/^(ROUND|ROUNDUP|ROUNDDOWN|TRUNC|FIXED|DOLLAR)$/.test(name) && a.length > 1) magnitude(a[1], 100);
    if (["CUMIPMT","CUMPRINC","IPMT","DB","DDB","PPMT"].includes(name)) {
      const indices = {CUMIPMT:[1,3,4], CUMPRINC:[1,3,4], IPMT:[1,2], DB:[2,3], DDB:[2,3], PPMT:[1,2]}[name];
      for (const i of indices) magnitude(a[i], 1200);
    }
    if (name.startsWith("NETWORKDAYS")) {
      const days = a.slice(0, 2).map(d => typeof d === "number" ? d : Date.parse(d) / 86400000);
      if (days.some(d => !Number.isFinite(d) || Math.abs(d) > 100000) || Math.abs(days[0] - days[1]) > 3660)
        throw Error("NETWORKDAYS accepts a bounded span of up to 3660 days");
    }
  }

  function checkResult(value, depth = 0) {
    if (Array.isArray(value)) {
      if (depth >= 3 || value.length > 128) throw Error("Result exceeds array bounds");
      value.forEach(v => checkResult(v, depth + 1));
    } else if (value instanceof Error) {
      throw Error("Spreadsheet returned " + value.message.slice(0, 30));
    } else if (!(typeof value === "boolean" || (typeof value === "number" && Number.isFinite(value)) ||
                (typeof value === "string" && byteSize(value) <= 8192 && value.isWellFormed()))) {
      throw Error("Formula returned an unsupported or undefined result");
    }
  }

  function calculate(formulas, catalog, name, args) {
    if (typeof name !== "string" || !Object.hasOwn(catalog, name)) throw Error("Unknown formula");
    const spec = catalog[name];
    if (!Array.isArray(args) || !spec.arities.includes(args.length)) throw Error("Unsupported argument count");
    if (byteSize(JSON.stringify({name, args})) > 8192) throw Error("Formula input exceeds 8192 bytes");
    const state = {count:0};
    args.forEach((value, i) => {
      if (!spec.types[i].includes(value === null ? "null" : Array.isArray(value) ? "array" : typeof value)) throw Error("Unsupported argument type");
      validateCell(value, 0, state);
    });
    if (/^IM[A-Z]+$/.test(name)) {
      const rx = /^[+-]?(?:\d{1,6}(?:\.\d{1,8})?|\.\d{1,8})(?:[+-](?:\d{1,6}(?:\.\d{1,8})?|\.\d{1,8})?[ij])?$|^[+-]?(?:\d{1,6}(?:\.\d{1,8})?|\.\d{1,8})?[ij]$/;
      for (const value of args) {
        if (typeof value === "string" && !rx.test(value)) throw Error("Expected bounded complex number");
      }
      if (name === "IMPOWER" && Math.abs(args[1]) > 32) throw Error("Complex power exponent exceeds bound");
    }
    // Calendar inputs are explicit civil days; do not accept ambiguous locale dates.
    const calendar = ["DATE","DATEVALUE","DATEDIF","DAYS360","EDATE","EOMONTH","ISOWEEKNUM","NETWORKDAYS","NETWORKDAYS.INTL","WEEKNUM","WORKDAY","WORKDAY.INTL","YEARFRAC"];
    if(calendar.includes(name)){
      const validDate = v => typeof v==="string" && /^\d{4}-\d{2}-\d{2}$/.test(v) && v>="1901-01-01"&&v<="2099-12-31"&&Number.isFinite(Date.parse(v+"T00:00:00Z"))&&new Date(v+"T00:00:00Z").toISOString().slice(0,10)===v;
      const int=(v,lo,hi)=>Number.isInteger(v)&&v>=lo&&v<=hi;
      if(name==="DATE"){
        if(!int(args[0],1901,2099)||!int(args[1],1,12)||!int(args[2],1,31)||!validDate(String(args[0])+"-"+String(args[1]).padStart(2,"0")+"-"+String(args[2]).padStart(2,"0")))throw Error("Invalid calendar date");
      } else {
        if(!validDate(args[0]))throw Error("Expected bounded ISO calendar day");
        if(["DATEDIF","DAYS360","NETWORKDAYS","NETWORKDAYS.INTL","YEARFRAC"].includes(name)){
          if(!validDate(args[1])||args[1]<args[0])throw Error("Expected ordered ISO calendar days");
          if((Date.parse(args[1])-Date.parse(args[0]))/86400000>3660)throw Error("Date span exceeds 10 years");
        }
        if(name==="DATEDIF"&&!["Y","M","D"].includes(args[2]))throw Error("Use Y, M or D");
        if(["EDATE","EOMONTH"].includes(name)&&!int(args[1],-120,120))throw Error("Month offset too large");
        if(name==="NETWORKDAYS"&&args.length===3&&(!Array.isArray(args[2])||!args[2].every(validDate)))throw Error("Invalid ISO holiday list");
        if(["NETWORKDAYS.INTL","WORKDAY.INTL"].includes(name)&&args.length===3&&![1,2,3,4,5,6,7,11,12,13,14,15,16,17].includes(args[2]))throw Error("Invalid weekend code");
        if(name.startsWith("WORKDAY")&&!int(args[1],-2000,2000))throw Error("Workday offset too large");
        if(name==="WEEKNUM"&&args.length===2&&![1,2,21].includes(args[1]))throw Error("Unsupported week convention");
        if(name==="YEARFRAC"&&args.length===3&&![0,2,3,4].includes(args[2]))throw Error("Unsupported day-count basis");
      }
    }
    const arrOps=["CHOOSECOLS","CHOOSEROWS","COLUMNS","DROP","EXPAND","HSTACK","INDEX","ROWS","TAKE","TRANSPOSE","VSTACK"];
    const integer=(v,lo,hi)=>Number.isInteger(v)&&v>=lo&&v<=hi;
    const literal=x=>typeof x==="string"||typeof x==="boolean"||typeof x==="number"&&Number.isFinite(x);
    function matrix(v){
      if(!Array.isArray(v)||v.length<1||v.length>32||!Array.isArray(v[0])||v[0].length<1||v[0].length>32||!v.every(r=>Array.isArray(r)&&r.length===v[0].length&&r.every(literal)))throw Error("Expected bounded rectangular literal matrix");
      return [v.length,v[0].length];
    }
    if(arrOps.includes(name)){
      const [rows,cols]=matrix(args[0]);
      if(name==="CHOOSECOLS"||name==="CHOOSEROWS"){
        const n=name==="CHOOSECOLS"?cols:rows;
        if(!args.slice(1).every(i=>integer(i,-n,n)&&i!==0))throw Error("Index outside matrix");
      }
      if(name==="INDEX"&&(!integer(args[1],1,rows)||!integer(args[2],1,cols)))throw Error("Index outside matrix");
      if(name==="DROP"){
        if(!integer(args[1],1-rows,rows-1)||args.length===3&&!integer(args[2],1-cols,cols-1))throw Error("Drop must leave a nonempty matrix");
      }
      if(name==="TAKE"){
        if(!integer(args[1],-rows,rows)||args[1]===0||args.length===3&&(!integer(args[2],-cols,cols)||args[2]===0))throw Error("Take must select a nonempty matrix range");
      }
      if(name==="EXPAND"&&(!integer(args[1],rows,32)||!integer(args[2],cols,32)||args[1]*args[2]>768))throw Error("Invalid bounded expand shape");
      if(name==="HSTACK"||name==="VSTACK"){
        const shapes=args.map(matrix);
        if(name==="HSTACK"&&shapes.some(([r,c])=>r!==rows)||name==="VSTACK"&&shapes.some(([r,c])=>c!==cols))throw Error("Stack shapes must align");
        const rr=name==="HSTACK"?rows:shapes.reduce((n,[r])=>n+r,0),cc=name==="VSTACK"?cols:shapes.reduce((n,[r,c])=>n+c,0);
        if(rr>64||cc>64||rr*cc>768)throw Error("Stack shape too large");
      }
    }
    if(name==="CHOOSE"&&!integer(args[0],1,args.length-1))throw Error("Choice index outside values");
    if(name==="MATCH"||name==="LOOKUP"){
      const v=args[1];if(!Array.isArray(v)||v.length===0||v.length>64||!v.every(literal))throw Error("Expected bounded lookup vector");
      if(name==="MATCH"&&args[2]!==0)throw Error("Exact match mode only");
      if(name==="LOOKUP"&&(!v.every((x,i)=>typeof x==="number"&&(!i||x>v[i-1]))||!Array.isArray(args[2])||args[2].length!==v.length||!args[2].every(literal)))throw Error("Expected ascending numeric lookup keys and aligned values");
    }
    if(name==="ROMAN"&&!integer(args[0],1,3999))throw Error("Roman range 1 to 3999");
    if(name==="ARABIC"&&!/^(?=[MDCLXVI]+$)M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})$/.test(args[0]))throw Error("Expected canonical uppercase Roman numeral");
    if(name==="BASE"&&(!integer(args[0],0,1e12)||!integer(args[1],2,36)||args.length===3&&!integer(args[2],0,64)))throw Error("Invalid bounded integer conversion");
    if(name==="DECIMAL"){
      const [v,b]=args;
      if(!integer(b,2,36)||!/^[0-9A-Za-z]{1,40}$/.test(v))throw Error("Invalid bounded numeral");
      let n=0;
      for(const x of v.toUpperCase()){const digit="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ".indexOf(x);if(digit<0||digit>=b)throw Error("Digit invalid for radix");n=n*b+digit;if(n>1e12)throw Error("Integer magnitude exceeds bound")}
    }
    // Narrow, bounded educational distribution domain. No endpoint inverse,
    // pathological shape, extreme tail or nonintegral count is admitted.
    const positive=v=>typeof v==="number"&&v>=0.1&&v<=100;
    const nonneg=v=>typeof v==="number"&&v>=0&&v<=500;
    const prob=v=>typeof v==="number"&&v>=0.001&&v<=0.999;
    const count=v=>integer(v,0,100);
    const df=v=>integer(v,1,100);
    const signed=v=>typeof v==="number"&&Math.abs(v)<=100;
    let valid=true;
    const a=args;
    if(name==="BETA.DIST"||name==="BETA.INV"){
      const lo=a.length>4?a[a.length-2]:0,hi=a.length>4?a[a.length-1]:1;
      valid=signed(lo)&&signed(hi)&&hi-lo>=0.1&&positive(a[1])&&positive(a[2])&&(name.endsWith("INV")?prob(a[0]):a[0]>lo&&a[0]<hi);
    }
    if(name==="BINOM.DIST")valid=count(a[0])&&df(a[1])&&a[0]<=a[1]&&prob(a[2]);
    if(name==="BINOM.DIST.RANGE")valid=df(a[0])&&prob(a[1])&&count(a[2])&&a[2]<=a[0]&&(a.length===3||count(a[3])&&a[3]>=a[2]&&a[3]<=a[0]);
    if(name==="BINOM.INV")valid=df(a[0])&&prob(a[1])&&prob(a[2]);
    if(name==="CHISQ.DIST")valid=nonneg(a[0])&&a[0]>0&&df(a[1]);
    if(name==="CHISQ.INV")valid=prob(a[0])&&df(a[1]);
    if(name==="EXPON.DIST")valid=nonneg(a[0])&&positive(a[1]);
    if(name==="F.DIST")valid=nonneg(a[0])&&a[0]>0&&df(a[1])&&df(a[2]);
    if(name==="F.INV")valid=prob(a[0])&&df(a[1])&&df(a[2]);
    if(name==="GAMMA"||name==="GAMMALN")valid=positive(a[0]);
    if(name==="GAMMA.DIST"||name==="WEIBULL.DIST")valid=nonneg(a[0])&&a[0]>0&&positive(a[1])&&positive(a[2]);
    if(name==="GAMMA.INV")valid=prob(a[0])&&positive(a[1])&&positive(a[2]);
    if(name==="HYPGEOM.DIST")valid=a.slice(0,4).every(count)&&a[3]>0&&a[1]<=a[3]&&a[2]<=a[3]&&a[0]>=Math.max(0,a[1]+a[2]-a[3])&&a[0]<=Math.min(a[1],a[2]);
    if(name==="LOGNORM.DIST")valid=nonneg(a[0])&&a[0]>0&&Math.abs(a[1])<=10&&a[2]>=0.1&&a[2]<=5;
    if(name==="LOGNORM.INV")valid=prob(a[0])&&Math.abs(a[1])<=10&&a[2]>=0.1&&a[2]<=5;
    if(name==="NEGBINOM.DIST")valid=count(a[0])&&df(a[1])&&prob(a[2]);
    if(name==="NORM.DIST")valid=signed(a[0])&&signed(a[1])&&positive(a[2]);
    if(name==="NORM.INV")valid=prob(a[0])&&signed(a[1])&&positive(a[2]);
    if(name==="POISSON.DIST")valid=count(a[0])&&positive(a[1]);
    if(name==="T.DIST")valid=signed(a[0])&&df(a[1]);
    if(name==="T.INV")valid=prob(a[0])&&df(a[1]);
    if(!valid)throw Error("Outside bounded distribution domain");
    if(/^BESSEL[IJKY]$/.test(name)&&!(a[0]>=0.5&&a[0]<=12&&integer(a[1],0,8)))throw Error("Bessel range x 0.5 to 12, integer order 0 to 8");
    if(name==="ERF"&&Math.abs(a[0])>8)throw Error("Bounded real error function");
    if(name==="FISHER"&&Math.abs(a[0])>=0.999999)throw Error("Fisher correlation outside stable open interval");
    if(name==="FISHERINV"&&Math.abs(a[0])>8)throw Error("Fisher inverse range too large");
    const numericVector=(v,lo,hi)=>Array.isArray(v)&&v.length>=1&&v.length<=64&&v.every(x=>typeof x==="number"&&Number.isFinite(x)&&x>=lo&&x<=hi);
    if(["GEOMEAN","HARMEAN"].includes(name)&&!(numericVector(a[0],0.001,1000)&&a[0].length<=32))throw Error("Expected bounded positive vector");
    if(name==="MODE.MULT"&&!numericVector(a[0],-1e6,1e6))throw Error("Expected bounded numeric sample");
    if(name==="PROB"&&!(numericVector(a[0],-1e6,1e6)&&numericVector(a[1],0,1)&&a[0].length===a[1].length&&a[0].every((v,i)=>i===0||v>a[0][i-1])&&Math.abs(a[1].reduce((s,x)=>s+x,0)-1)<=1e-10&&a[2]<=a[3]))throw Error("Expected ordered distinct values, normalized masses, and ordered interval");
    checkCost(name, args);
    // Normalize already bounded JSON into this realm for upstream matrix functions.
    args = JSON.parse(JSON.stringify(args));
    let fn = formulas;
    for (const component of name.split(".")) {
      if (!Object.hasOwn(fn, component)) throw Error("Formula unavailable");
      fn = fn[component];
    }
    formulas.utils.date.useSerial();
    let value;
    if (["BITAND", "BITOR", "BITXOR", "BITLSHIFT", "BITRSHIFT"].includes(name)) {
      // JavaScript Number bit operators silently narrow integers to signed 32-bit.
      // The spreadsheet domain is unsigned 48-bit, all exactly representable as Number.
      const [a, b] = args;
      if (!Number.isInteger(a) || a < 0 || !Number.isInteger(b)) throw Error("Expected integer bit operands");
      const x = BigInt(a), y = BigInt(b);
      if (name === "BITLSHIFT" || name === "BITRSHIFT") {
        if (Math.abs(b) > 53) throw Error("Shift magnitude exceeds 53");
        value = Number(name === "BITLSHIFT" ? x << y : x >> y);
      } else {
        if (b < 0) throw Error("Expected unsigned bit operands");
        value = Number(name === "BITAND" ? x & y : name === "BITOR" ? x | y : x ^ y);
      }
      if (value > 2 ** 48 - 1) throw Error("Unsigned 48-bit result overflow");
    } else if (name === "T.DIST") {
      // The vendor's legacy T.DIST implements positive-x tail counts,
      // not the boolean CDF/density interface. Use the beta identity.
      const [x,v,cumulative]=args;
      if(cumulative){
        const tail=x===0?0.5:0.5*formulas.BETA.DIST(v/(v+x*x),v/2,0.5,true);
        value=x<=0?tail:1-tail;
      }else{
        value=Math.exp(formulas.GAMMALN((v+1)/2)-formulas.GAMMALN(v/2)-0.5*Math.log(v*Math.PI)-(v+1)/2*Math.log1p(x*x/v));
      }
    } else if (name === "DATEVALUE") {
      // ISO civil date serial must not depend on local timezone.
      value = (Date.parse(args[0]+"T00:00:00Z")-Date.UTC(1899,11,30))/86400000;
    } else if (["IMLN","IMLOG2","IMLOG10"].includes(name)) {
      // Formula.js 4.6.1 uses atan(imag/real), losing the quadrant.
      const re = formulas.IMREAL(args[0]), im = formulas.IMAGINARY(args[0]);
      if (!Number.isFinite(re) || !Number.isFinite(im) || (re === 0 && im === 0)) throw Error("Undefined complex logarithm");
      const base = name === "IMLOG2" ? Math.LN2 : name === "IMLOG10" ? Math.LN10 : 1;
      const x = Math.log(Math.hypot(re, im)) / base, y = Math.atan2(im, re) / base;
      value = formulas.COMPLEX(x, y, args[0].endsWith("j") ? "j" : "i");
    } else if (name === "WORKDAY" || name === "WORKDAY.INTL") {
      const dateArgs = args.slice();
      // A bare ISO day is midnight UTC in JS. The calendar routine advances local
      // dates, so construct that day explicitly at local midnight in every timezone.
      if (typeof dateArgs[0] === "string" && /^\d{4}-\d{2}-\d{2}$/.test(dateArgs[0])) {
        dateArgs[0] += "T00:00:00";
      }
      const date = fn(...dateArgs);
      if (!(date instanceof Date) || !Number.isFinite(date.getTime())) throw Error("Unsupported workday result");
      const day = Date.UTC(date.getFullYear(), date.getMonth(), date.getDate());
      value = (day - Date.UTC(1899, 11, 31)) / 86400000 + (day >= Date.UTC(1900, 2, 1) ? 1 : 0);
    } else {
      value = fn(...args);
    }
    if(name==="BASE"&&typeof value==="string")value=value.toUpperCase();
    checkResult(value);
    const result = {formula: name, value};
    if (byteSize(JSON.stringify(result)) > 16384) throw Error("Formula result exceeds byte budget");
    return result;
  }

  return Object.freeze({calculate});
})();
