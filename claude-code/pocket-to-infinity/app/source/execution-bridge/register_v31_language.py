"""Local-only language calculations from reviewed Codex v31 source."""
from pocket_executor import Route
from language import LANGUAGE, compute, validate

def schema(value):
    if isinstance(value,list):
        return {"type":"array","minItems":1,"items":schema(value[0])}
    if isinstance(value,str):
        return {"type":"string","minLength":1}
    return {"type":"number"}

def routes():
    return {k:Route(desc,"Codex v31 bounded local language analysis","local_compute",lambda a,http,k=k:compute(k,a),lambda a,k=k:validate(k,a),input_schema={"type":"object","properties":{n:schema(v) for n,v in sample.items()},"required":list(sample),"additionalProperties":False}) for k,(desc,sample) in LANGUAGE.items()}
