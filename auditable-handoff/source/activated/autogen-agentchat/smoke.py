# Offline AssistantAgent construction + run against a dummy in-process
# ChatCompletionClient (autogen-ext Replay client is not a dependency of
# autogen-agentchat, so the dummy is authored here). No network/keys.
import asyncio, importlib.metadata as md
from autogen_agentchat.agents import AssistantAgent
from autogen_core.models import (ChatCompletionClient, CreateResult,
                                 ModelFamily, RequestUsage)

class DummyClient(ChatCompletionClient):
    async def create(self, messages, **kwargs):
        return CreateResult(finish_reason="stop",
                            content="synthetic offline reply",
                            usage=RequestUsage(prompt_tokens=1, completion_tokens=3),
                            cached=False)
    async def create_stream(self, messages, **kwargs):
        yield "synthetic offline reply"
        yield await self.create(messages, **kwargs)
    async def close(self): pass
    def actual_usage(self): return RequestUsage(prompt_tokens=1, completion_tokens=3)
    def total_usage(self): return RequestUsage(prompt_tokens=1, completion_tokens=3)
    def count_tokens(self, messages, **kwargs): return 1
    def remaining_tokens(self, messages, **kwargs): return 1000
    @property
    def capabilities(self):
        return {"vision": False, "function_calling": False, "json_output": False}
    @property
    def model_info(self):
        return {"vision": False, "function_calling": False, "json_output": False,
                "family": ModelFamily.UNKNOWN, "structured_output": False}

agent = AssistantAgent(name="u2_smoke", model_client=DummyClient(),
                       system_message="You are a test agent.")
assert agent.name == "u2_smoke"
result = asyncio.run(agent.run(task="say hi"))
texts = [getattr(m, "content", "") for m in result.messages]
assert any("synthetic offline reply" in str(t) for t in texts), texts
print("PASS autogen-agentchat", md.version("autogen-agentchat"),
      "AssistantAgent dummy-client reply:", texts[-1])
