from agents import Agent, function_tool
@function_tool
def add(a:int,b:int)->int: return a+b
ag=Agent(name="u1",instructions="test",tools=[add])
assert ag.name=="u1" and len(ag.tools)==1
print("PASS openai-agents Agent+tool constructed offline")
