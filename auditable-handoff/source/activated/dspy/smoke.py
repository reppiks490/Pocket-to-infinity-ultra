import dspy
from dspy.utils.dummies import DummyLM
lm = DummyLM([{"answer": "42"}])
dspy.configure(lm=lm)
class QA(dspy.Signature):
    """Answer the question."""
    question: str = dspy.InputField()
    answer: str = dspy.OutputField()
pred = dspy.Predict(QA)(question="meaning of life?")
assert "42" in str(pred.answer), pred
print("PASS dspy DummyLM offline answer", pred.answer)
