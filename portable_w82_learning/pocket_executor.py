"""Pure local compatibility types. No external action or general executor."""
from dataclasses import dataclass
import json
class Refused(ValueError):pass
class ProviderError(RuntimeError):pass
@dataclass(frozen=True)
class Route:
    description:str
    source:str
    binding:str
    call:object
    validate:object
    input_schema:dict
def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()

