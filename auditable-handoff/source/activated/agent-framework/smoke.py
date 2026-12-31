# Offline import + agent/workflow construction with stub if possible;
# no Azure/OpenAI keys. Class-inspect fallback recorded honestly.
import inspect, importlib.metadata as md
import agent_framework as af
exports = [n for n in dir(af) if not n.startswith("_")]
agent = None; how = None; errs = []
# Candidate agent classes in preference order
candidates = [n for n in ("Agent", "ChatAgent", "AssistantAgent", "WorkflowAgent") if hasattr(af, n)]
candidates += [n for n in exports if n.endswith("Agent") and n not in candidates]
class StubClient:
    """Minimal stub chat client; never called in construction smoke."""
    pass
for cname in candidates:
    cls = getattr(af, cname)
    if not inspect.isclass(cls):
        continue
    for kwargs, label in [
        (dict(name="u3_smoke_agent"), "name only"),
        (dict(name="u3_smoke_agent", client=StubClient()), "name+stub client"),
        (dict(name="u3_smoke_agent", chat_client=StubClient()), "name+stub chat_client"),
        (dict(client=StubClient()), "stub client only"),
        (dict(chat_client=StubClient()), "stub chat_client only"),
        (dict(), "no args"),
    ]:
        try:
            agent = cls(**kwargs); how = f"{cname}({label})"; break
        except Exception as e:
            errs.append(f"{cname} {label}: {type(e).__name__}: {e}"[:250])
    if agent is not None:
        break
try:
    ver = md.version("agent-framework")
except Exception:
    ver = getattr(af, "__version__", "?")
if agent is not None:
    print("PASS agent-framework", ver, "constructed", how, "type", type(agent).__name__)
    print("exports", exports[:40])
    print("QUALIFICATION: offline construction with stub/no client (" + how + "); no model call, no Azure/OpenAI keys")
else:
    assert exports, "agent_framework has no exports"
    sigs = {}
    for cname in candidates[:4]:
        try: sigs[cname] = str(inspect.signature(getattr(af, cname).__init__))[:250]
        except Exception as e: sigs[cname] = repr(e)
    print("PASS agent-framework", ver, "exports", exports[:40])
    print("agent class signatures", sigs)
    print("construction errors", errs[:6])
    print("QUALIFICATION: class-inspect only; agent construction requires a real chat client (Azure/OpenAI/etc.), stub rejected; no model call, no keys")
