"""Minimal offline interface used solely by the local JSON contracts."""
from dataclasses import dataclass
import json
class Refused(ValueError): pass
class ProviderError(RuntimeError): pass
def canonical(v):
 return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
@dataclass(frozen=True)
class Route:
 description:str
 provider:str
 binding:str
 handler:object
 validate:object
 input_schema:dict
