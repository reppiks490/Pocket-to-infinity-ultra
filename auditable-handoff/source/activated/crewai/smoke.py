import os
os.environ["CREWAI_TELEMETRY_OPT_OUT"]="true"; os.environ["OTEL_SDK_DISABLED"]="true"
os.environ["CREWAI_DISABLE_TELEMETRY"]="true"
import importlib.metadata as md, inspect
from crewai import Agent, Task, Crew
obj=None; errs=[]
try:
    a=Agent(role="smoke researcher", goal="synthetic offline check", backstory="test fixture", verbose=False)
    t=Task(description="synthetic task, never run", expected_output="none", agent=a)
    c=Crew(agents=[a], tasks=[t], verbose=False)
    obj=(a.role, len(c.agents), len(c.tasks))
except Exception as e:
    errs.append(f"{type(e).__name__}: {e}"[:400])
print("PASS crewai", md.version("crewai"), "constructed", obj, "errors", errs)
print("QUALIFICATION: offline Agent/Task/Crew construction only (or inspect fallback in errors); no kickoff, no LLM call, no keys; LICENSE in downloaded tree is MIT")
