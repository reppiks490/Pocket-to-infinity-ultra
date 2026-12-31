from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel
ag=Agent(TestModel(), output_type=int)
r=ag.run_sync("give a number")
assert isinstance(r.output,int)
print("PASS pydantic-ai TestModel output", r.output)
