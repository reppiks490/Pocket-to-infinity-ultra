from pathlib import Path
p=Path(__file__).resolve().parent
html=(p/"page.template.html").read_text()
for marker,n in (("/*MODEL*/","model.js"),("/*APP*/","app.js")):
 data=(p/n).read_text()
 assert "</script" not in data.lower()
 html=html.replace(marker,data)
(p/"index.html").write_text(html)
