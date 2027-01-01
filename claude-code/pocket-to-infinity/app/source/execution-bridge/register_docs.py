from pocket_executor import Route,Refused
from document_structure import outline,links,audit_anchors
MAP={"doc.markdown_outline":outline,"doc.markdown_link_inventory":links,"doc.markdown_anchor_audit":audit_anchors}
SCHEMA={"type":"object","properties":{"text":{"type":"string","maxLength":8000}},"required":["text"],"additionalProperties":False}
def validate(a):
 if not isinstance(a,dict) or set(a)!={"text"} or not isinstance(a["text"],str) or len(a["text"])>8000:raise Refused("invalid bounded text")
 return a
def additional_routes():
 return {k:Route(k,"local deterministic Markdown subset","local_compute",lambda a,http,f=f:f(a["text"]),validate,input_schema=SCHEMA) for k,f in MAP.items()}
