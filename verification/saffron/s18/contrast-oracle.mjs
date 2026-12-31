// Independent, fixed-input opaque sRGB reference, not a Pocket host.
const fixtures=[
  {colors:{black:"#000000",white:"#ffffff",gray:"#777777"},pairs:[
    {id:"below",foreground:"gray",background:"white",minimum:4.5},
    {id:"near",foreground:"gray",background:"white",minimum:4.4780895},
    {id:"exact",foreground:"black",background:"white",minimum:21}]},
  {colors:{r:"#ff0000",b:"#0000ff",g:"#00ff00"},pairs:[
    {id:"r-b",foreground:"r",background:"b",minimum:2},
    {id:"g-b",foreground:"g",background:"b",minimum:4.5},
    {id:"self",foreground:"r",background:"r",minimum:1}]},
  {colors:{low:"#0a0a0a",high:"#0b0b0b",white:"#ffffff"},pairs:[
    {id:"knee-low",foreground:"low",background:"white",minimum:20},
    {id:"knee-high",foreground:"high",background:"white",minimum:20}]}
];
const weights=[.2126,.7152,.0722];
// Integer-channel breakpoint: 10/255 < .04045; 11/255 > .04045.
function intensity(s){
  return [0,1,2].reduce((sum,i)=>{
    const v=parseInt(s.slice(1+2*i,3+2*i),16);
    return sum+weights[i]*(v<=10?v/3294.6:Math.pow((v+14.025)/269.025,2.4));
  },0);
}
const rows=fixtures.map(input=>({input,expected:input.pairs.map(p=>{
  const a=intensity(input.colors[p.foreground]),b=intensity(input.colors[p.background]);
  const ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
  return {id:p.id,ratio,meets_minimum:ratio>=p.minimum};
})}));
console.log(JSON.stringify(rows));
