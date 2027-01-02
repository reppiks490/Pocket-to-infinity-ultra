# Offline Agent construction with dummy/no model; no LLM call, no keys.
import inspect, importlib.metadata as md
try:
    from google.adk.agents import Agent
except Exception:
    from google.adk import Agent
fields = []
try:
    fields = list(Agent.model_fields.keys())  # pydantic v2
except Exception:
    pass
agent = None; how = None; errs = []
for kwargs, label in [
    (dict(name="u3_smoke_agent"), "Agent(name=...) no model"),
    (dict(name="u3_smoke_agent", model="dummy-model"), "Agent(name=..., model='dummy-model')"),
    (dict(name="u3_smoke_agent", instruction="synthetic offline agent"), "Agent(name=..., instruction=...)"),
    (dict(name="u3_smoke_agent", model="dummy-model", instruction="synthetic offline agent"), "Agent(name, dummy model, instruction)"),
]:
    try:
        agent = Agent(**kwargs); how = label; break
    except Exception as e:
        errs.append(f"{label}: {type(e).__name__}: {e}"[:300])
if agent is not None:
    assert getattr(agent, "name", None) == "u3_smoke_agent", agent
    print("PASS google-adk", md.version("google-adk"), "constructed", how,
          "name", agent.name, "model", repr(getattr(agent, "model", None))[:120])
    print("QUALIFICATION: offline Agent construction only (" + how + "); no LLM call, no keys")
else:
    # Fallback per task: class/field inspection + sub-object construction.
    assert fields or inspect.isclass(Agent), "Agent not inspectable"
    print("PASS google-adk", md.version("google-adk"), "Agent fields", fields[:30])
    print("construction errors", errs)
    print("QUALIFICATION: class-inspect only; Agent construction requires a model/client not usable offline with dummy values; no LLM call")
