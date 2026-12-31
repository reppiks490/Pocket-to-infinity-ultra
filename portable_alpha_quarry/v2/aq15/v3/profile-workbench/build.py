import pathlib,hashlib,base64
p=pathlib.Path(__file__).parent
fixed=(p/"model_pinned.js").read_bytes()
assert hashlib.sha256(fixed).hexdigest()=="043321fffab1bab79dd5d56b6d92a8fb7108466051a44aa6e33afc7dd8cc6cbe"
script=fixed.decode()+"\n"+(p/"profile_model.js").read_text()+"\n"+(p/"profile_ui.js").read_text()
h=base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
(p/"index.html").write_text((p/"page.template.html").read_text().replace("SCRIPT_HASH",h).replace("SCRIPT_CONTENT",script))
