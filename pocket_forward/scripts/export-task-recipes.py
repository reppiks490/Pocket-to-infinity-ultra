import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution-bridge'))
from task_recipes import RECIPES
print(json.dumps(RECIPES,separators=(',',':'),ensure_ascii=False))
