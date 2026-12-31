"""Deterministic HTML assembly; no dependencies."""
import pathlib,hashlib,base64
p=pathlib.Path(__file__).parent
script=(p/"model.js").read_text()+"\n"+(p/"ui.js").read_text()
h=base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
result=(p/"page.template.html").read_text().replace("SCRIPT_HASH",h).replace("SCRIPT_CONTENT",script)
(p/"index.html").write_text(result)
