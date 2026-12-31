import json
from pathlib import Path
from rational_dot import rational_dot
cases=json.loads(Path(__file__).with_name("fixtures.json").read_text())
positive=refused=0
for c in cases:
    try:
        actual=rational_dot(c["args"])
    except ValueError:
        assert c["expected"] is None,c
        refused+=1
    else:
        assert actual==c["expected"],c
        positive+=1
print(json.dumps({"positive":positive,"refused":refused}))
