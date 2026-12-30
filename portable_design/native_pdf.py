"""Bounded local report PDF using ReportLab. Literal ASCII text only; no file inputs."""
import io,re
def clean(s,n):
 if type(s)is not str or not s.strip() or len(s)>n or not re.fullmatch(r"[ -~\n]+",s):raise ValueError("ASCII text bounds")
 return s
def report_pdf(a):
 if type(a)is not dict or set(a)!={"title","sections"}:raise ValueError("fields")
 title=clean(a["title"],100)
 if "\n" in title:raise ValueError("title")
 if type(a["sections"])is not list or not 1<=len(a["sections"])<=12:raise ValueError("sections")
 prepared=[];total=len(title)
 for s in a["sections"]:
  if type(s)is not dict or set(s)!={"heading","paragraphs"}:raise ValueError("section")
  h=clean(s["heading"],100)
  if "\n" in h:raise ValueError("heading")
  if type(s["paragraphs"])is not list or not 1<=len(s["paragraphs"])<=8:raise ValueError("paragraphs")
  p=[clean(x,1500) for x in s["paragraphs"]];total+=len(h)+sum(map(len,p))
  if total>14000:raise ValueError("text budget")
  prepared.append((h,p))
 from reportlab.pdfgen import canvas
 from reportlab.lib.pagesizes import letter
 from reportlab.lib.colors import HexColor
 from reportlab.pdfbase.pdfmetrics import stringWidth
 out=io.BytesIO();c=canvas.Canvas(out,pagesize=letter,invariant=1,pageCompression=1);c.setTitle(title);c.setAuthor("Pocket to Infinity")
 w,h=letter;page=0;y=0
 def footer():
  c.setFont("Helvetica",9);c.setFillColor(HexColor("#475569"));c.drawString(48,30,"POCKET / REPORT");c.drawRightString(w-48,30,str(page));c.showPage()
 def start():
  nonlocal page,y
  page+=1
  if page>24:raise ValueError("page budget")
  c.setFillColor(HexColor("#0F172A"));c.rect(0,h-64,w,64,stroke=0,fill=1)
  c.setFillColor(HexColor("#FFFFFF"));c.setFont("Helvetica-Bold",11);c.drawString(48,h-38,"POCKET TO INFINITY")
  y=h-90
 def wrapped(s,font,size):
  for line in s.split("\n"):
   if not line:yield "";continue
   part=""
   for char in line:
    if part and stringWidth(part+char,font,size)>w-96:
     n=part.rfind(" ")
     if n>0:yield part[:n];part=part[n+1:]+char
     else:yield part;part=char
    else:part+=char
   if part:yield part
 def write(s,font,size,leading,color):
  nonlocal y
  for line in wrapped(s,font,size):
   if y<60:footer();start()
   c.setFillColor(HexColor(color));c.setFont(font,size);c.drawString(48,y,line);y-=leading
 start();write(title,"Helvetica-Bold",23,28,"#0F172A");y-=14
 for heading,pars in prepared:
  if y<110:footer();start()
  write(heading,"Helvetica-Bold",15,20,"#0E7490");y-=5
  for p in pars:write(p,"Helvetica",11,15,"#1E293B");y-=8
  y-=6
 footer();c.save();raw=out.getvalue()
 if not raw.startswith(b"%PDF-") or len(raw)>300000:raise ValueError("artifact bounds")
 return raw
