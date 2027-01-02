# Offline Agent construction + reply against in-process dummy ChatModelBase.
# No LLM keys, no network.
import asyncio, importlib.metadata as md
from agentscope.agent import Agent
from agentscope.credential import CredentialBase
from agentscope.message import UserMsg, TextBlock
from agentscope.model import ChatModelBase, ChatResponse
from agentscope.formatter import OpenAIChatFormatter

class DummyModel(ChatModelBase):
    def __init__(self):
        super().__init__(credential=CredentialBase(name="dummy-offline"),
                         model="dummy-offline",
                         parameters=ChatModelBase.Parameters(), stream=False)
        self.formatter = OpenAIChatFormatter()
    async def _call_api(self, model_name, messages, tools=None,
                        tool_choice=None, **kwargs):
        return ChatResponse(
            content=[TextBlock(text="synthetic offline reply")], is_last=True)

agent = Agent(name="u3_smoke", system_prompt="You are a test agent.",
              model=DummyModel())
assert agent.name == "u3_smoke"
msg = UserMsg(name="user", content="say hi")
reply = asyncio.run(agent.reply(msg))
text = reply.get_text_content()
assert "synthetic offline reply" in text, reply
print("PASS agentscope", md.version("agentscope"),
      "Agent dummy-model reply:", text)
