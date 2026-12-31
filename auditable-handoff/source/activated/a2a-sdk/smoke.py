import importlib.metadata as md, inspect
import a2a
exports = [n for n in dir(a2a) if not n.startswith("_")]
made = None; errs = []
try:
    from a2a.types import AgentCard, AgentCapabilities
    card = AgentCard(name="smoke-agent", description="synthetic",
                     version="0.0.1", capabilities=AgentCapabilities(),
                     default_input_modes=["text"], default_output_modes=["text"], skills=[])
    made = (card.name, card.version)
except Exception as e:
    errs.append(f"{type(e).__name__}: {e}"[:300])
assert made == ("smoke-agent", "0.0.1"), (made, errs)
print("PASS a2a-sdk", md.version("a2a-sdk"), "AgentCard", made)
print("QUALIFICATION: official A2A Python SDK (a2a-sdk) offline type construction/inspect; A2A record is the protocol spec repo, no agent server run, no network")
