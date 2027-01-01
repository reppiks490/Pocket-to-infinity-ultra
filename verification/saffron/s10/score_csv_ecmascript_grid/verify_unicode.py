"""Exact ordinary Unicode label serialization on two runtimes."""
import json,hashlib,unicodedata,subprocess
from pathlib import Path
P=Path(__file__).resolve().parent
assert hashlib.sha256((P/"score_csv.mjs").read_bytes()).hexdigest()=="64bb22c61d9ebb6cc06d5868d8ff704b9dc5678385a79ed1986b5db70452c177"
assert hashlib.sha256((P/"score_coverage.mjs").read_bytes()).hexdigest()=="f3da9786530c874ded2faeb34cd308eb6143d19a168c01471095e593149f8e44"
assert hashlib.sha256((P/"score_round.mjs").read_bytes()).hexdigest()=="597d4f9ca6fbb8d7761f7a07af56adf02a7658b21a508fbfd1906b7f13e357ec"
samples=["", "café", "cafe\u0301", "雪", "🙂", "👩\u200d🔬", "a\r\nb", '"quoted",comma', "\u007f", "\u0085", "\u2028", "\u2029", "\u3000", "ไทย", "العربية", "नमस्ते","🇺🇸","\u0000","\u001f","\ufeff"]
results=json.loads(subprocess.run(["node",str(P/"grid_node.mjs")],input=json.dumps(samples).encode(),capture_output=True,check=True,timeout=30).stdout)
assert results==[json.dumps(x,ensure_ascii=True,separators=(",",":")) for x in samples]
assert all(json.loads(v)==x for x,v in zip(samples,results))
assert results[1]!=results[2] and unicodedata.normalize("NFC",samples[1])==unicodedata.normalize("NFC",samples[2])
print(json.dumps(dict(cases=len(samples),exact_ascii_matches=len(samples),roundtrip_matches=len(samples),normalization_not_applied=True,python_unicode_version=unicodedata.unidata_version,rows=[dict(codepoints=len(x),utf8_bytes=len(x.encode()),utf16_units=len(x.encode("utf-16-le"))//2,canonical=v) for x,v in zip(samples,results)]),indent=2,sort_keys=True))
