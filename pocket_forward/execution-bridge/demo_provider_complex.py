"""Real local MCP process implementing a typed inspection tool; demo only."""
import sys,json
SCHEMA={"type":"object","properties":{"value":{"$ref":"#/$defs/input"}},"required":["value"],"additionalProperties":False,"$defs":{"input":{"anyOf":[{"type":"integer","minimum":1},{"type":"string","minLength":1}]}}}
for line in sys.stdin:
 try:
  r=json.loads(line)
  if "id" not in r:continue
  method=r.get("method")
  if method=="initialize":o={"protocolVersion":"2025-11-25","capabilities":{"tools":{}},"serverInfo":{"name":"pocket-typed-demo","version":"1"}}
  elif method=="tools/list":o={"tools":[{"name":"inspect","inputSchema":SCHEMA}]}
  elif method=="tools/call":
   v=r["params"]["arguments"]["value"];o={"structuredContent":{"value":v,"kind":"integer" if type(v)is int else "string"}}
  else:o={}
  print(json.dumps({"jsonrpc":"2.0","id":r["id"],"result":o}),flush=True)
 except Exception:break
