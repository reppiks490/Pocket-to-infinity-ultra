import json
from pathlib import Path
from header_paths import header_paths,restore_headers
f=json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf-8"))
for c in f["positive"]:
    assert header_paths(c["args"])==c["expected"]
    assert restore_headers(c["expected"])==c["args"]
for c in f["negative"]:
    try:
        (header_paths if c["operation"]=="forward" else restore_headers)(c["args"])
    except ValueError:pass
    else:raise AssertionError("Expected refusal")
print(json.dumps({"positive":len(f["positive"]),"refused":len(f["negative"])}))
