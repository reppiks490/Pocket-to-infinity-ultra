// Deterministic, self-contained SVG elements. Interpolate only encoded text and internally computed numbers.
import {file,requireInput as need,round} from './schema.mjs'
import {xml} from './office.mjs'
export const ink='#183933',sub='#4c675f',paper='#faf9f3',faint='#d7e2da',white='#ffffff'
export const colors=['#176a60','#c95230','#5858a2','#a67924','#ac405f','#376a9f','#4a7e39','#84487f','#387e86','#876445','#4b5965','#884133']
export const pale=['#b4ded2','#f9c6ac','#d5d1f8','#f4d38d','#eec4d1','#badbf0','#c1deb4','#e3bfdc','#b6dfe5','#e7d4b8','#cfd7df','#ecc0b5']
export const color=i=>colors[i%colors.length],light=i=>pale[i%pale.length]
export const num=v=>{need(Number.isFinite(v)&&Math.abs(v)<=1e11,'Coordinates outside the drawing');return String(round(v,3))}
export const fmt=v=>v===0?'0':Math.abs(v)>=1e6||Math.abs(v)<.001?Number(v.toPrecision(3)).toExponential():String(+v.toPrecision(5))
export function shorten(t,length){
 const a=[...String(t)]
 return a.length>length?a.slice(0,Math.max(1,length-1)).join('')+'…':a.join('')
}
export function txt(x,y,t,size=16,c=ink,anchor='start',weight=400,limit=0,props=''){
 const s=String(t)
 const extra=limit?'<title>'+xml(s)+'</title>':''
 const text=limit?shorten(s,limit):s
 return '<text x="'+num(x)+'" y="'+num(y)+'" font-size="'+num(size)+'" font-weight="'+weight+'" fill="'+c+'" text-anchor="'+anchor+'"'+props+'>'+extra+xml(text)+'</text>'
}
export const rect=(x,y,w,h,c,r=0,attrs='')=>'<rect x="'+num(x)+'" y="'+num(y)+'" width="'+num(Math.max(0,w))+'" height="'+num(Math.max(0,h))+'" rx="'+r+'" fill="'+c+'"'+attrs+'/>'
export const circ=(x,y,r,c,attrs='')=>'<circle cx="'+num(x)+'" cy="'+num(y)+'" r="'+num(r)+'" fill="'+c+'"'+attrs+'/>'
export const line=(x,y,X,Y,c=faint,w=1,dashed='')=>'<line x1="'+num(x)+'" y1="'+num(y)+'" x2="'+num(X)+'" y2="'+num(Y)+'" stroke="'+c+'" stroke-width="'+w+'"'+(dashed?' stroke-dasharray="'+dashed+'"':'')+'/>'
export const path=(d,fill='none',stroke='none',w=1,attrs='')=>'<path d="'+d+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round"'+attrs+'/>'
export const shift=(x,y,t)=>'<g transform="translate('+num(x)+' '+num(y)+')">'+t+'</g>'
export const tip=(info,body)=>'<g><title>'+xml(info)+'</title>'+body+'</g>'
export const range=(lo,hi,p,q)=>v=>lo===hi?(p+q)/2:p+(v-lo)/(hi-lo)*(q-p)
export const bounds=(values,pad=0)=>{
 const lo=Math.min(...values),hi=Math.max(...values)
 if(lo===hi){const d=Math.max(1,Math.abs(lo)*.1);return [lo-d,hi+d]}
 const extra=pad*(hi-lo)
 return [lo-extra,hi+extra]
}
export const polar=(x,y,r,a)=>[x+r*Math.sin(a),y-r*Math.cos(a)]
export const points=rows=>'M'+rows.map(row=>row.map(num).join(' ')).join('L')
export const mix=(a,b,t)=>{
 const f=(s,i)=>parseInt(s.slice(i,i+2),16)
 return '#'+[1,3,5].map(i=>Math.round(f(a,i)*(1-t)+f(b,i)*t).toString(16).padStart(2,'0')).join('')
}
export function svgFile(name,title,desc,body,w=1080,h=720,bg=paper){
 const heading='<title id="t">'+xml(title)+'</title><desc id="d">'+xml(desc)+'</desc>'
 const svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" font-family="Arial, Helvetica, sans-serif" role="img" aria-labelledby="t d">'+heading+(bg?rect(0,0,w,h,bg):'')+body+'</svg>'
 need(svg.length<=5000000,'Reduce the drawing complexity')
 return file(name+'.svg','image/svg+xml',svg)
}
export function plate(name,title,kind,detail,body,marks,extra={}){
 const ts=Math.min(40,Math.max(20,Math.floor(1530/[...title].length)))
 const intro=rect(53,42,27,6,color(1),3)+txt(93,51,kind.toUpperCase(),14,sub,'start',700,0,' letter-spacing="2"')+
  txt(51,104,title,ts,ink,'start',700)+line(53,132,1027,132,'#aabeb3')+
  line(53,651,1027,651,'#aabeb3')+txt(52,690,detail,15,sub,'start',400,98)
 return {file:svgFile(name,title,kind+' · '+detail,intro+body),marks,...extra}
}
export const tau=2*Math.PI
