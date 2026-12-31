import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
function checkStatic(html){
 const css=html.match(/<style>(.*?)<\/style>/)?.[1];if(!css)throw Error("missing CSS");
 for(const token of ["background:#f4f6f9;color:#172537","background:white","background:#e4eaf1","color:#855313","color:#125c3d","min-width:42rem","overflow:auto","max-width:72rem","padding:1.2rem","minmax(min(100%,12rem),1fr)","gap:.6rem","padding:1rem"])if(!css.includes(token))throw Error("changed tokens "+token);
 function luminance(hex){let p=hex.replace("#","").match(/../g).map(v=>parseInt(v,16)/255).map(v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4);return 0.2126*p[0]+0.7152*p[1]+0.0722*p[2]}
 function contrast(a,b){let x=luminance(a),y=luminance(b);return (Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)}
 const pairs=[["body","#172537","#f4f6f9"],["cards/table","#172537","#ffffff"],["table header","#172537","#e4eaf1"],["missing text","#855313","#ffffff"],["observed text","#125c3d","#ffffff"]];
 const contrasts=pairs.map(([role,fg,bg])=>({role,fg,bg,ratio:+contrast(fg,bg).toFixed(6),pass:contrast(fg,bg)>=4.5}));
 if(contrasts.some(v=>!v.pass)||contrast("#ffffff","#ffffff")!==1)throw Error("contrast control");
 const widths=[320,375,768,1280].map(viewport=>{let main=Math.min(viewport-2*1.2*16,72*16),section=main-2*16-2;return {viewport,main:+main.toFixed(2),conditional_table_container:+section.toFixed(2),minimum_local_scroll:+Math.max(0,42*16-section).toFixed(2),card_columns:Math.min(4,Math.max(1,Math.floor((main+0.6*16)/(12*16+0.6*16))))}});
 return {contrast_threshold:4.5,contrasts,white_control:1,widths,root_assumption_px:16,scope:"Static CSS arithmetic only. Actual content widths may exceed minimum, no viewport, keyboard, zoom, print or assistive technology executed."}
}
const html=readFileSync(process.argv[2],"utf8");
if(createHash("sha256").update(html).digest("hex")!=="d414f64791660e2f75cd6cb6e41d400d201ea8a9d07ab153e643b4539f98bb40")throw Error("source mismatch");
console.log(JSON.stringify(checkStatic(html),null,2));
