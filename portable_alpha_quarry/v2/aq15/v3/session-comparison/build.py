import pathlib,hashlib,base64
p=pathlib.Path(__file__).parent
a=(p/"model_pinned.js").read_bytes();b=(p/"profile_model_pinned.js").read_bytes()
assert hashlib.sha256(a).hexdigest()=="043321fffab1bab79dd5d56b6d92a8fb7108466051a44aa6e33afc7dd8cc6cbe"
assert hashlib.sha256(b).hexdigest()=="8be18d742a5dd47207c2eeec00a2ffb79cc4b685e6496d8bc444939304af991a"
script=a.decode()+"\n"+b.decode()+"\n"+(p/"comparison_model.js").read_text()+"\n"+(p/"comparison_ui.js").read_text()
h=base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
(p/"index.html").write_text((p/"page.template.html").read_text().replace("SCRIPT_HASH",h).replace("SCRIPT_CONTENT",script))
