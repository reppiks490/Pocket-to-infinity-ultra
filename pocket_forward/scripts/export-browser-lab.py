"""Return the portable contracts for bundled JS implementations."""
import json
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'execution-bridge'))
from lab_core import TOOLS
import lab_operations
import lab_files
import lab_mapping
import lab_sky

entries=json.loads((root/'portable/REA/source-bindings.json').read_text())
names=sorted({n for x in entries.values() for n in x['bindings']})
names+=["doc.docx_create","doc.xlsx_create","doc.pdf_create"]
names+=["mapping.local_grid","mapping.clip_path","mapping.window_queries","mapping.label_point"]
names+=["sky."+k for k in ("sun_position","moon_position","daylight","moon_windows","shadows","photo_schedule","lunar_phases","array_exposure")]
print(json.dumps([dict(route=k,example_arguments=TOOLS[k].example,description=TOOLS[k].description,
                       input_schema=TOOLS[k].schema) for k in names],allow_nan=False))
