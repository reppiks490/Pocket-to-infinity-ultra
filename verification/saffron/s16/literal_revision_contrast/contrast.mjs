// Fixed source contrast checks only.
const pairs=[["#152539","#f4f7fa",4.5],["#152539","#ffffff",4.5],["#152539","#e2edf5",4.5],["#405569","#ffffff",4.5],["#254c73","#e2edf5",3],["#4c6174","#ffffff",3],["#4c6174","#e2edf5",3],["#792f24","#e2edf5",3],["#12635f","#e2edf5",3],["#792f24","#ffffff",3],["#12635f","#ffffff",3],["#254c73","#ffffff",3]];
function lum(s){return [0.2126,0.7152,0.0722].reduce((a,w,i)=>{const c=parseInt(s.slice(1+2*i,3+2*i),16)/255;return a+w*(c<=.04045?c/12.92:((c+.055)/1.055)**2.4)},0)}
const results=pairs.map(([fg,bg,threshold])=>{const a=lum(fg),b=lum(bg),ratio=(Math.max(a,b)+.05)/(Math.min(a,b)+.05);return{fg,bg,threshold,ratio:Number(ratio.toFixed(6)),pass:ratio>=threshold}});
if(results.some(x=>!x.pass))throw Error("contrast threshold");
console.log(JSON.stringify(results,null,2));
