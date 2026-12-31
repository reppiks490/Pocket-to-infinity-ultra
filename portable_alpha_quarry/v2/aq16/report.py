"""Offline signed uncertainty-budget report; inputs are already computed terms."""
import decimal as D
import html
import json
import re
import sys

D.getcontext().prec=40
def fail(message): raise ValueError(message)
def unique(pairs):
 out={}
 for k,v in pairs:
  if k in out: fail("duplicate JSON key")
  out[k]=v
 return out
def number(v):
 if not isinstance(v,str) or not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?",v): fail("variance requires bounded decimal string")
 return D.Decimal(v)
def label(v):
 if not isinstance(v,str) or not 1<=len(v)<=80 or any(ord(c)<32 or 127<=ord(c)<160 or 0xd800<=ord(c)<=0xdfff or ord(c) in (0xfffe,0xffff) for c in v): fail("invalid label")
 return v
def fmt(v):
 if not v: return "0"
 return format(v.normalize(),"f")
def report(req):
 if not isinstance(req,dict) or set(req)!={"title","unit","total","terms"}: fail("invalid envelope")
 title,unit=label(req["title"]),label(req["unit"])
 t=number(req["total"])
 if t<0: fail("declared variance must be nonnegative")
 terms=req["terms"]
 if not isinstance(terms,list) or not 1<=len(terms)<=24: fail("terms must contain 1–24 entries")
 rows=[]; seen=set()
 for term in terms:
  if not isinstance(term,dict) or set(term)!={"label","variance"}: fail("invalid term")
  name=label(term["label"])
  if name in seen: fail("duplicate term label")
  seen.add(name);rows.append((name,number(term["variance"])))
 total=sum((v for _,v in rows),D.Decimal(0))
 if total<0: fail("computed variance must be nonnegative")
 delta=total-t; status="MATCH" if delta==0 else "MISMATCH"
 scale=max(abs(v) for _,v in rows)
 h=100+len(rows)*32
 e=html.escape
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 {h}" width="640" height="{h}" role="img" aria-labelledby="chart-title chart-desc"><title id="chart-title">{e(title)}</title><desc id="chart-desc">Signed additive variance terms in {e(unit)}. Solid bars increase variance; hatched bars decrease it; dots indicate zero. Refer to the numbered table for exact values. {status}.</desc>',
 '<defs><pattern id="negative" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#fff"/><path d="M0 6L6 0" stroke="#1b1b1b" stroke-width="2"/></pattern></defs>',
 f'<line x1="320" x2="320" y1="35" y2="{h-30}" stroke="#222" stroke-width="2"/><text x="90" y="20" font-size="13">Decrease</text><text x="550" y="20" text-anchor="end" font-size="13">Increase</text>']
 geometry=[]; tr=[]; lines=[title,f"Variance unit: {unit}",f"{status}: declared {fmt(t)}, computed {fmt(total)}, difference {fmt(delta)}"]
 for i,(name,v) in enumerate(rows,1):
  width=int((abs(v)*230/scale).to_integral_value(rounding=D.ROUND_HALF_UP)) if scale else 0
  x=320-width if v<0 else 320
  y=38+(i-1)*32
  geometry.append({"label":name,"variance":fmt(v),"x":x,"width":width})
  sign="decrease" if v<0 else "increase" if v>0 else "zero"
  svg.append(f'<g><title>{e(name)}: {fmt(v)} {e(unit)} ({sign})</title><text x="12" y="{y+13}" font-size="12">{i}</text>')
  if width:
   svg.append(f'<rect x="{x}" y="{y}" width="{width}" height="18" fill="{"url(#negative)" if v<0 else "#245b7a"}" stroke="#222"/>')
  elif v!=0: svg.append(f'<path d="M{319 if v<0 else 321} {y}v18" stroke="#222" stroke-width="1"/>')
  else: svg.append(f'<circle cx="320" cy="{y+9}" r="4" fill="#222"/>')
  svg.append(f'<text x="625" y="{y+13}" font-size="12" text-anchor="end">{fmt(v)}</text></g>')
  tr.append(f'<tr><td>{i}</td><th scope="row">{e(name)}</th><td>{fmt(v)}</td><td>{sign}</td></tr>')
  lines.append(f"{i}. {name}: {fmt(v)} ({sign})")
 svg.append("</svg>"); svg="".join(svg)
 plain="\n".join(lines)+"\n"
 summary=f"{status}: declared {fmt(t)}, computed {fmt(total)}, difference {fmt(delta)}"
 page=f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title><style>body{{font:1rem system-ui;margin:1rem;color:#111;background:#fff}}svg{{max-width:100%;height:auto}}table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #444;text-align:left;padding:.4em;overflow-wrap:anywhere}}@media print{{body{{margin:0}}}}</style><main><h1>{e(title)}</h1><p>Variance unit: {e(unit)}</p><p>{e(summary)}</p>{svg}<table><caption>Exact signed additive contributions</caption><thead><tr><th scope="col">Row</th><th scope="col">Term</th><th scope="col">Value</th><th scope="col">Direction</th></tr></thead><tbody>{"".join(tr)}</tbody></table><p>Bars use a linear symmetric scale; nonzero values below one half pixel are indicated by a thin line. This report reconciles supplied terms only; it does not establish valid propagation or statistical confidence.</p></main></html>'
 return {"reconciled":delta==0,"computed_total":fmt(total),"difference":fmt(delta),"geometry":geometry,"svg":svg,"html":page,"text":plain}
def main():
 try:
  data=sys.stdin.buffer.read(65537)
  if len(data)>65536: fail("input limit")
  req=json.loads(data.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda x:fail("nonfinite JSON"))
  out=report(req)
  print(json.dumps(out,ensure_ascii=True,allow_nan=False,sort_keys=True));return 0
 except (ValueError,UnicodeError,RecursionError,D.DecimalException) as exc:
  print(json.dumps({"error":str(exc)[:200]},ensure_ascii=True));return 2
if __name__=="__main__": sys.exit(main())
