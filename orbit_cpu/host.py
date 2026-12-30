"""Run the same small language host with or without a checked local result."""
import importlib.util
import re
from decimal import Decimal,InvalidOperation
from .assets import require
from ultra.common import encode

NUMBER=re.compile(r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?")
VALUE=re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def scalar(value):
    require(type(value) in (str,int,float) and len(str(value))<=64 and VALUE.fullmatch(str(value)),
            "Choose one finite numeric output. Text is never interpreted as an instruction.")
    try:
        valid=Decimal(str(value)).is_finite()
    except InvalidOperation:
        valid=False
    require(valid,"Expected a finite value.")
    return str(value)


def answer(text):
    """A completion is correct only if it contains exactly one number and it matches."""
    numbers=NUMBER.findall(text)
    if len(numbers)!=1:
        return None
    try:
        result=Decimal(numbers[0].replace(",",""))
        return result if result.is_finite() else None
    except InvalidOperation:
        return None


def prompt(question,verified=None):
    require(type(question) is str and 1<=len(question)<=1600)
    check="" if verified is None else "\nChecked calculation for this question: "+scalar(verified)+"."
    return question+check+"\nRespond with just the final number."


def model_or_none(folder):
    if folder is None or importlib.util.find_spec("numpy") is None:
        return None
    from .model import Model
    return Model(folder)


def reply(model,question,checked=None,limit=12,*,decimal_only=False):
    def generate(text):
        fn=model.number if decimal_only else model.answer
        return fn(text,limit)
    if checked is None:
        require(model is not None,"The optional CPU language model is unavailable.")
        return dict(status="MODEL_ONLY",completion=generate(prompt(question)))
    value=scalar(checked["value"])
    # The measured value has priority. Model text is never sent to any operation.
    out=dict(status="LOCAL_RESULT",value=checked["value"],evidence=checked,model_used=False)
    if model is not None:
        try:
            completion=generate(prompt(question,value))
        except (ValueError,ArithmeticError,MemoryError):
            out.update(model_status="UNAVAILABLE")
            return out
        estimate=answer(completion["text"])
        out.update(completion=completion,model_used=True,model_agreed=estimate==Decimal(value))
    return out
