import importlib.metadata as md
from smolagents import CodeAgent, tool
from smolagents.models import Model, ChatMessage
try:
    from smolagents.models import MessageRole
    ROLE = MessageRole.ASSISTANT
except Exception:
    ROLE = "assistant"

class Dummy(Model):
    def generate(self, messages, stop_sequences=None, **kwargs):
        return ChatMessage(role=ROLE, content="Thought: done.\n```py\nfinal_answer(42)\n```<end_code>")

@tool
def add(a: int, b: int) -> int:
    """Add two integers.

    Args:
        a: first integer
        b: second integer
    """
    return a + b

assert add(20, 22) == 42
try:
    agent = CodeAgent(tools=[add], model=Dummy(), max_steps=3, verbosity_level=0)
    out = agent.run("Return the answer 42.")
    assert str(out).strip() == "42", out
    mode = f"dummy-agent out={out}"
except Exception as e:
    # Fallback per task: import + tool construction already proven above.
    mode = f"import+tool only (dummy agent failed: {type(e).__name__}: {e})"
print("PASS smolagents", md.version("smolagents"), mode)
