"""Render an explicit precomputed AQ08 covariance receipt. No covariance computation."""
import decimal as D, fractions as F, html, json, re, sys
class Invalid(ValueError):pass
def need(ok,msg):
 if not ok:raise Invalid(msg)
def unique(pairs):
 d={}
 for k,v in pairs:
  need(k not in d,"duplicate_json_key");d[k]=v
 return d
def names(v,limit):
 need(isinstance(v,list) and 1<=len(v)<=limit and all(isinstance(x,str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",x) for x in v),"invalid_names")
 need(len(set(v))==len(v),"duplicate_name")
 return v
def dims(x,lim):
 need(isinstance(x,list) and len(x)==7 and all(type(v)is int and abs(v)<=lim for v in x),"invalid_dimension");return x
def rational(x):
 need(isinstance(x,str) and re.fullmatch(r"-?(?:0|[1-9][0-9]{0,95})/[1-9][0-9]{0,95}",x),"invalid_rational")
 f=F.Fraction(x)
 need(x==f"{f.numerator}/{f.denominator}","noncanonical_rational");return f
def unit(v):
 return " ".join(k+"^"+str(x) for k,x in zip(("m","kg","s","A","K","mol","cd"),v) if x) or "1"
def matrix_shape(m,n):
 need(isinstance(m,list) and len(m)==n and all(isinstance(r,list)and len(r)==n for r in m),"invalid_matrix_shape")
def report(obj):
 need(isinstance(obj,dict) and set(obj)=={"title","receipt"},"invalid_envelope")
 title=obj["title"];r=obj["receipt"]
 need(isinstance(title,str) and 1<=len(title)<=100 and all(32<=ord(c)<127 or 160<=ord(c)<=0xd7ff or 0xe000<=ord(c)<=0xfffd or 0x10000<=ord(c)<=0x10ffff for c in title),"invalid_title")
 fields={"input_names","output_names","output_dimensions","covariance_exact","covariance_dimensions","input_covariance_psd","input_covariance_rank","output_covariance_psd","output_covariance_rank","standard_uncertainties_decimal_34sig","scope"}
 need(isinstance(r,dict) and set(r)==fields,"invalid_receipt_schema")
 ins=names(r["input_names"],16);outs=names(r["output_names"],8);n=len(outs)
 od=r["output_dimensions"];need(isinstance(od,list) and len(od)==n,"output_dimensions");od=[dims(x,16) for x in od]
 need(r["input_covariance_psd"] is True and r["output_covariance_psd"] is True,"receipt_psd_flag")
 ir,orank=r["input_covariance_rank"],r["output_covariance_rank"]
 need(type(ir)is int and type(orank)is int and 0<=ir<=len(ins) and 0<=orank<=min(n,ir),"rank_metadata")
 u=r["standard_uncertainties_decimal_34sig"]
 need(isinstance(u,list) and len(u)==n,"uncertainty_shape")
 for x in u:
  need(isinstance(x,str) and len(x)<=100 and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,4})?",x),"uncertainty_metadata")
  d=D.Decimal(x);need(d.is_finite() and d>=0,"uncertainty_metadata")
 need(isinstance(r["scope"],str) and len(r["scope"])<=1024,"invalid_scope")
 vals=r["covariance_exact"];pd=r["covariance_dimensions"];matrix_shape(vals,n);matrix_shape(pd,n)
 q=[[rational(x) for x in row] for row in vals]
 for i in range(n):
  need(q[i][i]>=0,"negative_diagonal")
  for j in range(n):
   need(q[i][j]==q[j][i],"asymmetric_covariance")
   need(dims(pd[i][j],32)==[a+b for a,b in zip(od[i],od[j])],"pair_dimension_mismatch")
 e=html.escape
 note="Precomputed signed covariance only. All cells use equal area; sign states are not magnitude or correlation. Pair units are declared coherent SI dimensions. PSD/rank/uncertainty claims are supplied metadata, not revalidated by this renderer. No coverage or calibration inference."
 w=104+112*n;h=120+72*n
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc"><title id="title">{e(title)}</title><desc id="desc">{e(note)} Numbered row and column labels correspond to the exact table. Bold cell borders identify diagonal variance.</desc><defs><pattern id="neg" width="7" height="7" patternUnits="userSpaceOnUse"><rect width="7" height="7" fill="white"/><path d="M0 7L7 0" stroke="#6a6a6a" stroke-width="1.4"/></pattern><pattern id="zero" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="white"/><circle cx="4" cy="4" r="1.3" fill="#666"/></pattern></defs><text x="12" y="18" font-size="13">Equal-area sign grid | bold = variance</text>']
 rows=[];lines=[title,note];mat=[]
 for j in range(n):svg.append(f'<text x="{144+112*j}" y="59" text-anchor="middle" font-size="13">#{j+1}</text>')
 for i in range(n):
  svg.append(f'<text x="40" y="{112+72*i}" text-anchor="middle" font-size="13">#{i+1}</text>')
  cs=[];tab=[]
  for j in range(n):
   v=q[i][j];sign="positive" if v>0 else "negative" if v<0 else "zero";kind="variance" if i==j else "covariance";d=pd[i][j];us=unit(d);value=vals[i][j];x=88+112*j;y=76+72*i;desc=f"{outs[i]} × {outs[j]}: {value} [{us}] ({kind}; {sign})"
   cs.append({"row":i,"col":j,"row_name":outs[i],"col_name":outs[j],"value":value,"dimension":d,"unit":us,"sign":sign,"diagonal":i==j,"x":x,"y":y})
   fill={"positive":"#d7e7ef","negative":"url(#neg)","zero":"url(#zero)"}[sign]
   disp=value if len(value)<=16 else "see table"
   svg.append(f'<g data-row="{i}" data-col="{j}"><title>{e(desc)}</title><rect x="{x}" y="{y}" width="108" height="68" fill="{fill}" stroke="#222" stroke-width="{3 if i==j else 1}"/><text x="{x+54}" y="{y+25}" text-anchor="middle" font-size="12" stroke="white" stroke-width="3" paint-order="stroke">{sign.upper()}</text><text x="{x+54}" y="{y+45}" text-anchor="middle" font-size="11" stroke="white" stroke-width="3" paint-order="stroke">{e(disp)}</text></g>')
   tab.append(f'<td><strong>{e(value)}</strong><br>{e(us)}<br>{sign}; {kind}</td>');lines.append(desc)
  mat.append(cs);rows.append(f'<tr><th scope="row">#{i+1} {e(outs[i])} [{e(unit(od[i]))}]</th>{"".join(tab)}</tr>')
 svg.append("</svg>");svg="".join(svg);text="\n".join(lines)+"\n"
 heads="".join(f'<th scope="col">#{i+1} {e(a)} [{e(unit(od[i]))}]</th>' for i,a in enumerate(outs))
 page=f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)}</title><style>body{{font:1rem system-ui;margin:1rem;color:#111;background:#fff}}svg{{max-width:100%;height:auto}}.scroll{{overflow-x:auto}}table{{border-collapse:collapse;min-width:30em;width:100%}}th,td{{border:1px solid #444;text-align:left;padding:.4em;overflow-wrap:anywhere}}@media print{{body{{margin:0}}}}</style><main><h1>{e(title)}</h1><p>{e(note)}</p>{svg}<div class="scroll"><table><caption>Exact signed covariance matrix and pairwise units</caption><thead><tr><th scope="col">Output</th>{heads}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></main></html>'
 return {"matrix":mat,"output_names":outs,"svg":svg,"html":page,"text":text,"limitations":note}
def main():
 try:
  b=sys.stdin.buffer.read(131073);need(len(b)<=131072,"input_limit")
  obj=json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Invalid("nonfinite_json")))
  print(json.dumps(report(obj),sort_keys=True,ensure_ascii=True));return 0
 except (ValueError,UnicodeError,TypeError,RecursionError,D.DecimalException) as exc:
  print(json.dumps({"error":str(exc)[:200]}));return 2
if __name__=="__main__":sys.exit(main())
