"""Fixed equal-width integer histogram with accessible standalone SVG."""
import json,re,sys,xml.etree.ElementTree as ET
def chart(a):
    if type(a) is not dict or set(a)!={"title","minimum","maximum","bins","values"}:raise ValueError()
    title,lo,hi,n,values=a["title"],a["minimum"],a["maximum"],a["bins"],a["values"]
    if type(title) is not str or not 1<=len(title)<=80 or not title.strip() or re.search(r"[\x00-\x1f\x7f-\x9f\ufffe\uffff]",title):raise ValueError()
    title.encode("utf-8","strict")
    if any(type(x) is not int for x in (lo,hi,n)) or not -10**6<=lo<hi<=10**6 or not 1<=n<=24 or (hi-lo)%n!=0:raise ValueError()
    if type(values) is not list or len(values)>4096 or any(type(x) is not int or abs(x)>10**9 for x in values):raise ValueError()
    step=(hi-lo)//n;counts=[0]*n;below=above=0
    for x in values:
        if x<lo:below+=1
        elif x>hi:above+=1
        else:counts[min(n-1,(x-lo)//step)]+=1
    bins=[{"low":lo+i*step,"high":lo+(i+1)*step,"count":k,"includes_high":i==n-1} for i,k in enumerate(counts)]
    width=max(800,80+n*96);height=290;top=48;bottom=228;scale=max(1,max(counts))
    svg=ET.Element("svg",{"xmlns":"http://www.w3.org/2000/svg","viewBox":f"0 0 {width} {height}","role":"img","aria-labelledby":"title desc"})
    ET.SubElement(svg,"title",{"id":"title"}).text=title
    ET.SubElement(svg,"desc",{"id":"desc"}).text=f"Frequency counts: {', '.join(map(str,counts))}. Below range {below}, above range {above}. Final bin includes upper endpoint."
    ET.SubElement(svg,"rect",{"x":"0","y":"0","width":str(width),"height":str(height),"fill":"#ffffff"})
    ET.SubElement(svg,"text",{"x":"20","y":"25","font-size":"18","fill":"#111827"}).text=title
    ET.SubElement(svg,"line",{"x1":"40","x2":str(40+n*96),"y1":str(bottom),"y2":str(bottom),"stroke":"#111827"})
    for i,b in enumerate(bins):
        x=40+96*i;h=(bottom-top)*b["count"]//scale
        rect=ET.SubElement(svg,"rect",{"x":str(x),"y":str(bottom-h),"width":"96","height":str(h),"fill":"#2563eb","stroke":"#ffffff","data-bin":str(i)})
        ET.SubElement(rect,"title").text=str(b["count"])
        ET.SubElement(svg,"text",{"x":str(x+48),"y":str(bottom-h-5),"text-anchor":"middle","font-size":"12","fill":"#111827"}).text=str(b["count"])
        ET.SubElement(svg,"text",{"x":str(x+48),"y":"245","text-anchor":"middle","font-size":"10","fill":"#111827"}).text=f'{b["low"]}–{b["high"]}'
    ET.SubElement(svg,"text",{"x":"40","y":"270","font-size":"11","fill":"#111827"}).text=f"Below: {below}; above: {above}; final bin includes max."
    return {"bins":bins,"below":below,"above":above,"total":len(values),"svg":ET.tostring(svg,encoding="unicode")}
def unique(p):
    d={}
    for k,v in p:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(chart(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),ensure_ascii=True,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
