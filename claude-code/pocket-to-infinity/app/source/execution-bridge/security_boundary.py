"""Strict, bounded untrusted MCP JSON-line ingress. No credential or provider access."""
import json
import math

MAX_FRAME_BYTES = 262144
MAX_DEPTH = 64
MAX_NODES = 32768

def _unique_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON member")
        out[k] = v
    return out

def _invalid_constant(_):
    raise ValueError("nonfinite JSON value")

def parse_frame(frame):
    if len(frame) > MAX_FRAME_BYTES:
        raise ValueError("MCP frame too large")
    value = json.loads(frame.decode("utf-8", errors="strict"),
                       object_pairs_hook=_unique_pairs, parse_constant=_invalid_constant)
    stack = [(value, 0)]
    seen = 0
    while stack:
        v, depth = stack.pop()
        seen += 1
        if depth > MAX_DEPTH or seen > MAX_NODES:
            raise ValueError("MCP JSON structure exceeds bound")
        if isinstance(v, str):
            v.encode("utf-8", errors="strict")
        if isinstance(v, dict):
            for k in v:k.encode("utf-8", errors="strict")
            stack.extend((x, depth + 1) for x in v.values())
        elif isinstance(v, list):
            stack.extend((x, depth + 1) for x in v)
        elif type(v) is float and not math.isfinite(v):
            raise ValueError("Nonfinite JSON number")
    return value

def valid_rpc(value):
    if not isinstance(value, dict) or value.get("jsonrpc") != "2.0":
        return False
    method = value.get("method")
    if not isinstance(method, str) or not 1 <= len(method) <= 128:
        return False
    if "params" in value and not isinstance(value["params"], dict):
        return False
    i = value.get("id")
    return (i is None or isinstance(i, str) and len(i) <= 256
            or type(i) in (int, float) and abs(i) <= 2**53 - 1 and math.isfinite(i))

def read_frames(stream):
    """Yield bytes or None for a refused oversized frame, then recover next line.

    readline(size) bounds allocation; drain oversized frames in bounded chunks
    without treating continuation bytes as independent messages.
    """
    while True:
        frame = stream.readline(MAX_FRAME_BYTES + 1)
        if not frame:
            return
        if len(frame) > MAX_FRAME_BYTES:
            while not frame.endswith(b"\n"):
                frame = stream.readline(MAX_FRAME_BYTES + 1)
                if not frame:
                    break
            yield None
        else:
            yield frame

# Non-stream public REST: independently bounded provider response parsing.
MAX_PROVIDER_BYTES = 2_000_000
MAX_PROVIDER_DEPTH = 64
MAX_PROVIDER_NODES = 262_144

def parse_provider_json(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_PROVIDER_BYTES:
        raise ValueError("Provider response exceeds bound")
    try:
        value = json.loads(raw.decode("utf-8", errors="strict"),
                           object_pairs_hook=_unique_pairs, parse_constant=_invalid_constant)
    except RecursionError:
        raise ValueError("Provider JSON nesting exceeds bound") from None
    pending=[(value,0)];seen=0
    while pending:
        v,depth=pending.pop();seen+=1
        if depth>MAX_PROVIDER_DEPTH or seen>MAX_PROVIDER_NODES:
            raise ValueError("Provider JSON structure exceeds bound")
        if isinstance(v,str):v.encode("utf-8",errors="strict")
        elif isinstance(v,(dict,list)):
            if seen+len(pending)+len(v)>MAX_PROVIDER_NODES:
                raise ValueError("Provider JSON structure exceeds bound")
            if isinstance(v,dict):
                for k,x in v.items():
                    k.encode("utf-8",errors="strict");pending.append((x,depth+1))
            else:pending.extend((x,depth+1) for x in v)
        elif type(v) is float and not math.isfinite(v):
            raise ValueError("Nonfinite provider JSON number")
    return value
