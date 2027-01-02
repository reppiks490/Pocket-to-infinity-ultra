#!/usr/bin/env python3
"""Sugra API helper. Credential via dynamic_credentials surrogate only.
Usage:
  sugra.py health                      # unauthenticated system endpoint
  sugra.py get /api/v1/fred/series/GDP?limit=3   # authenticated read
Free tier: 50 requests/day. Be economical."""
import json, math, re, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
try:
    from dynamic_credentials import add_surrogate_to_request, read_json_response
except ImportError:
    add_surrogate_to_request = read_json_response = None

BASE = "https://sugra.ai"
HOSTS = ["sugra.ai", "mcp.sugra.ai"]
# Pre-adapter encoded-body declaration cap; not a streaming/decoded bound.
MAX_DECLARED_BODY_BYTES = 1024 * 1024

class RedirectRefused(RuntimeError):
    pass

class PayloadLimit(ValueError):
    pass

class ResponseRefused(ValueError):
    def __init__(self, code, status=None):
        self.code, self.status = code, status
        super().__init__(code)


# Store only wrapper-issued refusal facts. This is exception provenance
# for ordinary adapter faults, not protection from hostile in-process code.
_VALIDATION_ORIGIN = object()

def payload_limit():
    error=PayloadLimit()
    error.validation_origin=_VALIDATION_ORIGIN
    return error

def validation_refusal(code, status=None):
    error = ResponseRefused(code, status)
    error.validation_receipt = (_VALIDATION_ORIGIN, code, status)
    return error

def verified_refusal(error):
    receipt = getattr(error, "validation_receipt", None)
    return (type(receipt) is tuple and len(receipt)==3
            and receipt[0] is _VALIDATION_ORIGIN
            and type(error.code) is str and error.code==receipt[1]
            and (error.status is None or type(error.status) is int)
            and error.status==receipt[2])


def verify_response_identity(response, expected_url):
    """Only a complete HTTP 200 response at the originally requested URL."""
    code = response.status
    if type(code) is not int or not 100 <= code <= 599:
        raise validation_refusal("INVALID_RESPONSE")
    actual = response.geturl()
    if type(actual) is not str or actual != expected_url:
        raise validation_refusal("RESPONSE_TARGET_CHANGED")
    if code == 206 or response.headers.get("Content-Range") is not None:
        raise validation_refusal("PARTIAL_RESPONSE", code)
    if code != 200:
        raise validation_refusal("RATE_LIMITED" if code == 429 else "HTTP_ERROR", code)

def declared_content_type(response):
    # The wrapper accepts explicit JSON media labels only. Absence is
    # legacy adapter-owned; a label is not a proof that bytes decode.
    values=response.headers.get_all("Content-Type", [])
    if not values:return None
    if len(values)!=1 or type(values[0]) is not str:
        raise validation_refusal("INVALID_RESPONSE")
    value=values[0]
    if len(value)>1024 or any(not (32<=ord(c)<127 or c=="\t") for c in value):
        raise validation_refusal("INVALID_RESPONSE")
    base,separator,parameters=value.partition(";")
    label=base.strip(" \t").lower()
    if label!="application/json" and re.fullmatch(r"application/[a-z0-9!#$%&'*+.^_`|~-]+\+json",label) is None:
        raise validation_refusal("UNSUPPORTED_CONTENT_TYPE")
    # Accept ordinary token or quoted-string parameters without assuming
    # they prove decoding. Repeated or malformed labels cannot certify
    # one representation; an explicit charset must be UTF-8.
    token=r"[A-Za-z0-9!#$%&'*+.^_`|~-]+"
    param=re.compile(r'[ \t]*('+token+r')[ \t]*=[ \t]*('+token+r'|"(?:[\x20-\x21\x23-\x5b\x5d-\x7e]|\\[\x20-\x7e])*")[ \t]*')
    seen=set()
    while separator:
        match=param.match(parameters)
        if match is None:
            raise validation_refusal("INVALID_RESPONSE")
        name,raw=match.groups();name=name.lower()
        if name in seen:
            raise validation_refusal("INVALID_RESPONSE")
        seen.add(name)
        if raw.startswith('"'):
            raw=re.sub(r"\\(.)",r"\1",raw[1:-1])
        if name=="charset" and raw.lower()!="utf-8":
            raise validation_refusal("UNSUPPORTED_CONTENT_TYPE")
        rest=parameters[match.end():]
        if rest and not rest.startswith(";"):
            raise validation_refusal("INVALID_RESPONSE")
        separator=";" if rest else ""
        parameters=rest[1:] if rest else ""
    return value


def bounded_response_label(value,limit):
    if type(value) is not str or len(value)>limit or any(not (32<=ord(c)<127 or c=="\t") for c in value):
        raise validation_refusal("INVALID_RESPONSE")
    return value.strip(" \t")


def declared_content_encoding(response):
    # This wrapper does not own bounded decompression. Do not admit an
    # explicit compressed/unsupported representation based on encoded length.
    values = response.headers.get_all("Content-Encoding", [])
    if not values:
        return None
    if len(values) != 1 or type(values[0]) is not str:
        raise validation_refusal("INVALID_RESPONSE")
    if bounded_response_label(values[0],128).lower() != "identity":
        raise validation_refusal("UNSUPPORTED_CONTENT_ENCODING")
    return "identity"


def declared_transfer_encoding(response):
    # HTTPResponse understands a single chunked transfer coding. Unknown
    # framing remains adapter-owned; do not infer consumption or size.
    values = response.headers.get_all("Transfer-Encoding", [])
    chunked = getattr(response, "chunked", None)
    if not values:
        if chunked is True:
            raise validation_refusal("INVALID_RESPONSE")
        return None
    if len(values) != 1 or type(values[0]) is not str:
        raise validation_refusal("INVALID_RESPONSE")
    if bounded_response_label(values[0],128).lower() != "chunked":
        raise validation_refusal("UNSUPPORTED_TRANSFER_ENCODING")
    if chunked is not True:
        raise validation_refusal("INVALID_RESPONSE")
    return "chunked"


def verify_chunked_completion(response, *, consumed=False):
    """Require ordinary HTTPResponse parser state for explicit chunk framing.

    A partial body or manual close is not a completed parser receipt. This
    is not independent wire verification and performs no additional reads.
    Unknown framing remains adapter-owned.
    """
    try:
        chunk_left=response.chunk_left
        connection_closed=response.isclosed()
        explicitly_closed=response.closed
    except (AttributeError,TypeError,ValueError):
        raise validation_refusal("INVALID_RESPONSE") from None
    if type(connection_closed) is not bool or type(explicitly_closed) is not bool:
        raise validation_refusal("INVALID_RESPONSE")
    if chunk_left is not None or connection_closed is not consumed or explicitly_closed:
        raise validation_refusal("INCOMPLETE_RESPONSE" if consumed else "INVALID_RESPONSE")


def verify_lengthless_completion(response, *, consumed=False):
    # Only exact standard parser instances; opaque adapter state remains
    # adapter-owned. This is parser evidence, not independently read bytes.
    from http.client import HTTPResponse
    if type(response) is not HTTPResponse:return
    if (response.chunked is not False or type(response.chunk_left) is not str or response.chunk_left != "UNKNOWN"
            or response.length is not None or response.will_close is not True
            or type(response.isclosed()) is not bool or type(response.closed) is not bool):
        raise validation_refusal("INVALID_RESPONSE")
    if response.isclosed() is not consumed or response.closed:
        raise validation_refusal("INCOMPLETE_RESPONSE" if consumed else "INVALID_RESPONSE")


def standard_framing_identity(response):
    """Exact standard parser framing labels, excluding the remaining length.
    These labels should survive full decode and close for ordinary responses.
    Opaque adapter response types retain their existing receipt boundary.
    """
    from http.client import HTTPResponse
    if type(response) is not HTTPResponse:return None
    if (type(response.version) is not int or response.version not in (10,11)
            or type(response.will_close) is not bool or type(response.chunked) is not bool
            or (response.chunked and response.chunk_left is not None)
            or (not response.chunked and
                (type(response.chunk_left) is not str or response.chunk_left!="UNKNOWN"))):
        raise validation_refusal("INVALID_RESPONSE")
    return (response.version,response.will_close,response.chunked,response.chunk_left)


def verify_declared_parser_completion(response, *, consumed=False):
    from http.client import HTTPResponse
    if type(response) is not HTTPResponse:return
    if response.chunked is not False or type(response.isclosed()) is not bool or type(response.closed) is not bool:
        raise validation_refusal("INVALID_RESPONSE")
    if response.isclosed() is not consumed or response.closed:
        raise validation_refusal("INCOMPLETE_RESPONSE" if consumed else "INVALID_RESPONSE")


def declared_length(response):
    """Conservative Content-Length receipt; no extra reads or inferred EOF."""
    lengths = response.headers.get_all("Content-Length", [])
    if not lengths:
        return None
    if (len(lengths) != 1 or type(lengths[0]) is not str
            or response.headers.get_all("Transfer-Encoding", [])):
        raise validation_refusal("INVALID_RESPONSE")
    token = bounded_response_label(lengths[0],64)
    if re.fullmatch(r"[0-9]{1,20}", token) is None:
        raise validation_refusal("INVALID_RESPONSE")
    return int(token)


def verify_declared_length(response, expected, *, consumed=False):
    if declared_length(response) != expected:
        raise validation_refusal("INVALID_RESPONSE")
    if expected is None:
        # Legacy/lengthless responses remain adapter-owned. A known
        # integer parser length (including invalid boolean-as-integer)
        # with no length declaration contradicts this response framing.
        # Do not treat omitted/unknown adapter state as a verified count.
        if type(getattr(response,"length",None)) in (int,bool):
            raise validation_refusal("INVALID_RESPONSE")
        return
    remaining = getattr(response, "length", None)
    if type(remaining) is not int or not 0 <= remaining <= expected:
        raise validation_refusal("INVALID_RESPONSE")
    if remaining != (0 if consumed else expected):
        raise validation_refusal("INCOMPLETE_RESPONSE" if consumed else "INVALID_RESPONSE")


def encode_response(value):
    # The adapter already owns the read; bound our additional serialization
    # work and require ordinary JSON values, never coerced object keys.
    budget = 8000
    minimum_chars = 0
    pending = [(value, 0)]
    while pending:
        item, depth = pending.pop()
        if depth > 40:
            raise ValueError("response depth")
        budget -= 1
        if budget < 0:
            raise payload_limit()
        # JSON cannot encode these values in fewer characters than this
        # conservative lower bound (escaping/indentation only adds length).
        minimum_chars += 1
        if type(item) is str:
            minimum_chars += len(item) + 1
            if len(item) > 8000:
                raise payload_limit()
            item.encode("utf-8", errors="strict")
        elif type(item) is dict:
            if len(item) > budget - len(pending):
                raise payload_limit()
            for key, child in item.items():
                if type(key) is not str:
                    raise ValueError("nontext response key")
                if len(key) > 8000:
                    raise payload_limit()
                key.encode("utf-8", errors="strict")
                minimum_chars += len(key) + 3
                if minimum_chars > 8000:
                    raise payload_limit()
                pending.append((child, depth + 1))
        elif type(item) is list:
            if len(item) > budget - len(pending):
                raise payload_limit()
            pending.extend((child, depth + 1) for child in item)
        elif type(item) is int:
            # 2**26576 exceeds 10**8000; reject definitely oversized decimal
            # integers before requesting any string conversion.
            if item.bit_length() > 26576:
                raise payload_limit()
        elif type(item) is float:
            if not math.isfinite(item):
                raise ValueError("nonfinite response number")
        elif type(item) not in (bool, type(None)):
            raise ValueError("non-JSON response value")
        if minimum_chars > 8000:
            raise payload_limit()
    parts=[]; length=0
    for part in json.JSONEncoder(indent=1, ensure_ascii=True, allow_nan=False).iterencode(value):
        length += len(part)
        if length > 8000:
            raise payload_limit()
        parts.append(part)
    return "".join(parts)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RedirectRefused("redirect refused")

def fetch(path, auth):
    if type(auth) is not bool:
        print(json.dumps({"error_code": "INPUT_INVALID"}))
        sys.exit(1)
    # Require a visible ASCII origin-relative path/query, without fragments.
    if (not isinstance(path, str) or len(path) > 4096 or not path.startswith("/") or path.startswith("//")
            or "#" in path or "\\" in path or any(not 33 <= ord(c) <= 126 for c in path)
            or re.search(r"%(?![0-9a-fA-F]{2})|%(?:[01][0-9a-fA-F]|7[fF])", path)):
        print(json.dumps({"error_code": "INVALID_PATH"}))
        sys.exit(1)
    # Path-only ambiguity: a server may normalize dot segments or decoded
    # separators differently. Do not rewrite or reject ordinary query values.
    raw_path=path.split("?",1)[0]
    dotted=re.sub(r"%2[eE]",".",raw_path)
    if re.search(r"%(?:2[fF]|5[cC])",raw_path) or any(segment in (".","..") for segment in dotted.split("/")):
        print(json.dumps({"error_code":"INVALID_PATH"}))
        sys.exit(1)
    req = urllib.request.Request(BASE + path, headers={"Accept": "application/json", "Accept-Encoding": "identity"})
    if read_json_response is None or (auth and add_surrogate_to_request is None):
        print(json.dumps({"error_code": "ADAPTER_UNAVAILABLE"}))
        sys.exit(1)
    if auth:
        def target():
            return (req.full_url, req.type, req.host, req.selector, req.get_method(), req.data)
        expected_target = target()
        try:
            add_surrogate_to_request(req, "custom.sugra", allowed_hosts=HOSTS)
        except (Exception, SystemExit):
            # Broker diagnostics are not safe to echo; never fall back to anonymous transport.
            print(json.dumps({"error_code": "CREDENTIAL_UNAVAILABLE"}))
            sys.exit(1)
        try:
            # The broker may add its own credential headers, not modify
            # response negotiation or turn the read into a framed/ranged request.
            # Examine both urllib header stores before their merge can hide
            # duplicate declarations.
            stores=(req.headers,req.unredirected_hdrs)
            # Bound broker-added metadata before repeatedly inspecting header
            # labels. Never echo values or attempt to repair invalid metadata.
            if any(type(mapping) is not dict for mapping in stores) or sum(map(len,stores))>128:
                raise ValueError("header shape")
            total=0;seen_headers=set()
            for mapping in stores:
                for key,value in mapping.items():
                    if type(key) is not str or type(value) is not str or len(key)>256 or len(value)>65536:
                        raise ValueError("header shape")
                    if not re.fullmatch(r"[A-Za-z0-9!#$%&'*+.^_`|~-]+",key) or any(not (32<=ord(c)<127 or c=="\t") for c in value):
                        raise ValueError("header text")
                    normalized=key.lower()
                    if normalized in seen_headers:raise ValueError("duplicate header identity")
                    seen_headers.add(normalized)
                    total+=len(key)+len(value)
                    if total>65536:raise ValueError("header budget")
            def values(name):
                return [value for mapping in stores
                        for key, value in mapping.items() if key.casefold() == name]
            def exact_value(name, expected):
                found = values(name)
                return len(found) == 1 and type(found[0]) is str and found[0] == expected
            host_headers = values("host")
            # Credential-only augmentation is not proxy/routing authority.
            # Known forwarding identity and proxy credentials are not needed
            # for the origin read contract. This is not an exhaustive header
            # semantics allowlist; unrecognized ordinary metadata stays legacy.
            forwarding = any(h=="forwarded" or h.startswith("x-forwarded-")
                             or h in {"x-original-host","x-original-uri","x-original-method",
                                      "x-real-ip","proxy-authorization"} for h in seen_headers)
            changed = (forwarding or target() != expected_target or len(host_headers) > 1
                       or any(type(value) is not str or value.lower() != expected_target[2].lower()
                              for value in host_headers)
                       or not exact_value("accept", "application/json")
                       or not exact_value("accept-encoding", "identity")
                       or any(values(name) for name in
                              ("content-length", "transfer-encoding", "range", "if-range",
                               "if-match", "if-none-match", "if-modified-since", "if-unmodified-since",
                               "expect", "upgrade", "te", "trailer",
                               "connection", "proxy-connection", "keep-alive",
                               "content-range", "content-encoding", "content-type",
                               # Known proxy/application method and target overrides
                               # can change read semantics without mutating Request.
                               "x-http-method-override", "x-http-method", "x-method-override",
                               "x-original-url", "x-rewrite-url")))
        except Exception:
            changed = True
        if changed:
            print(json.dumps({"error_code":"REQUEST_CHANGED"}))
            sys.exit(1)
    opening_transport = False
    standard_parser_state = None
    initial_framing_identity = None
    observed_error = None
    observed_error_response = None
    def check_response_identity(response):
        nonlocal observed_error, observed_error_response
        try:
            verify_response_identity(response, BASE + path)
        except ResponseRefused as e:
            if e.status is not None:
                observed_error = (e,e.code,e.status)
                observed_error_response = response
            raise
    try:
        # Publish only after successful context cleanup; an adapter's own exit
        # must never become a raw command diagnostic or a second receipt.
        payload = None
        opener = urllib.request.build_opener(NoRedirect())
        opening_transport = True
        response = opener.open(req, timeout=60)
        opening_transport = False
        with response as r:
            # urllib response context entry returns itself. A substitute
            # object cannot bind its metadata to the opened transport.
            if r is not response:
                raise validation_refusal("INVALID_RESPONSE")
            check_response_identity(r)
            media_type = declared_content_type(r)
            encoding = declared_content_encoding(r)
            transfer_encoding = declared_transfer_encoding(r)
            length = declared_length(r)
            # Even a small decoded receipt does not justify an unbounded
            # declared transport read by the external adapter. Unknown
            # length remains adapter-owned, not verified within this cap.
            if length is not None and length > MAX_DECLARED_BODY_BYTES:
                raise validation_refusal("RESPONSE_BODY_LIMIT")
            initial_framing_identity=standard_framing_identity(r)
            verify_declared_length(r, length)
            if transfer_encoding=="chunked":verify_chunked_completion(r)
            elif length is None:verify_lengthless_completion(r)
            elif length>0:verify_declared_parser_completion(r)
            # An explicitly zero-byte HTTP 200 representation cannot contain
            # any JSON value. Refuse before the external decoding adapter;
            # unknown framing still remains adapter-owned.
            if length == 0:
                raise validation_refusal("EMPTY_RESPONSE")
            candidate = encode_response(read_json_response(r))
            # A live partial chunk parser may legitimately have positive
            # chunk_left; preserve the existing INCOMPLETE_RESPONSE result.
            if initial_framing_identity is not None:
                if not (r.chunked is True and not r.isclosed() and type(r.chunk_left) is int and r.chunk_left>=0):
                    if standard_framing_identity(r)!=initial_framing_identity:
                        raise validation_refusal("INVALID_RESPONSE")
            check_response_identity(r)
            if (declared_content_type(r) != media_type
                    or declared_content_encoding(r) != encoding
                    or declared_transfer_encoding(r) != transfer_encoding):
                raise validation_refusal("INVALID_RESPONSE")
            verify_declared_length(r, length, consumed=True)
            if transfer_encoding=="chunked":verify_chunked_completion(r,consumed=True)
            elif length is None:verify_lengthless_completion(r,consumed=True)
            elif length>0:verify_declared_parser_completion(r,consumed=True)
            # A context manager may suppress an exception from the final
            # identity check. Only commit the output after that check passes.
            from http.client import HTTPResponse
            # Standard parser state has an inspectable post-close contract.
            # Preserve exact field types as well as values; bool/int equality
            # and unknown opaque states must not silently certify cleanup.
            if type(r) is HTTPResponse:
                standard_parser_state=tuple((type(v),v) for v in
                    (r.length,r.chunked,r.chunk_left,r.will_close,r.version))
            payload = candidate
        if payload is None:
            raise ValueError("missing response")
        # Cleanup success does not establish that the validated receipt
        # remained attached to the same response metadata. Recheck ordinary
        # headers/identity only, not transport parser state after close.
        # A post-close mutation is invalid evidence, not a fresh HTTP status.
        try:
            verify_response_identity(r, BASE + path)
            if (declared_content_type(r)!=media_type
                    or declared_content_encoding(r)!=encoding
                    or declared_transfer_encoding(r)!=transfer_encoding
                    or declared_length(r)!=length):
                raise ValueError("response declaration changed")
            if length is None:verify_declared_length(r,None)
            elif length>0 and (type(getattr(r,"length",None)) is not int or r.length!=0):
                raise ValueError("declared parser completion changed after cleanup")
            if transfer_encoding=="chunked" and getattr(r,"chunk_left",None) is not None:
                raise ValueError("chunk parser completion changed after cleanup")
            if standard_parser_state is not None:
                if (r.closed is not True or r.isclosed() is not True
                        or tuple((type(v),v) for v in
                            (r.length,r.chunked,r.chunk_left,r.will_close,r.version))!=standard_parser_state
                        or standard_framing_identity(r)!=initial_framing_identity):
                    raise ValueError("standard parser state or context close contradicted")
        except (Exception,SystemExit):
            raise validation_refusal("INVALID_RESPONSE") from None
    except urllib.error.HTTPError as e:
        # An opener HTTPError is not proof of the requested endpoint's
        # status unless the response target also exactly matches the request.
        # Do not expose either URL, error body, or accessor diagnostics.
        code=actual=None
        cleanup_ok=False
        try:
            code=e.code
            if opening_transport:actual=e.geturl()
        except (Exception,SystemExit):
            pass
        finally:
            try:
                e.close()
                cleanup_ok=True
            except (Exception,SystemExit):pass
        # HTTPError is an error/redirect envelope, not a successful or
        # informational final response. Rebind the same status and target
        # after cleanup without reading or exposing its body.
        stable=False
        if cleanup_ok and opening_transport and type(code) is int and 300<=code<=599 and type(actual) is str:
            try:
                after_code,after_url=e.code,e.geturl()
                stable=type(after_code) is int and after_code==code and type(after_url) is str and after_url==actual
            except (Exception,SystemExit):pass
        if not stable:
            print(json.dumps({"error_code": "INVALID_RESPONSE"}))
        elif actual!=BASE+path:
            print(json.dumps({"error_code":"RESPONSE_TARGET_CHANGED"}))
        else:
            print(json.dumps({"http_status": code, "error_code": "RATE_LIMITED" if code == 429 else "HTTP_ERROR"}))
        sys.exit(1)
    except ResponseRefused as e:
        if not verified_refusal(e):
            print(json.dumps({"error_code": "INVALID_RESPONSE"}))
            sys.exit(1)
        receipt = {"error_code": e.code}
        if e.status is not None:
            # Only an actual identity check can establish a status. Rebind
            # the same refusal after the context manager has closed; an
            # adapter/cleanup exception or status mutation is not evidence.
            stable=False
            if (observed_error is not None and e is observed_error[0]
                    and (e.code,e.status)==observed_error[1:]):
                try:
                    verify_response_identity(observed_error_response, BASE + path)
                except ResponseRefused as after:
                    stable=(after.code,after.status)==observed_error[1:]
                except (Exception,SystemExit):pass
            if stable:receipt["http_status"] = e.status
            else:receipt={"error_code":"INVALID_RESPONSE"}
        print(json.dumps(receipt))
        sys.exit(1)
    except RedirectRefused:
        print(json.dumps({"error_code": "REDIRECT_REFUSED" if opening_transport else "INVALID_RESPONSE"}))
        sys.exit(1)
    except (urllib.error.URLError, OSError):
        # A decode, context cleanup, or preparation failure does not
        # establish that the transport open failed.
        print(json.dumps({"error_code": "TRANSPORT_UNAVAILABLE" if opening_transport else "INVALID_RESPONSE"}))
        sys.exit(1)
    except PayloadLimit as e:
        # A third-party adapter or cleanup failure cannot establish that
        # our bounded output serializer actually exceeded its limit.
        receipt=({"error_code":"OUTPUT_LIMIT","detail":"Request a smaller result."}
                 if getattr(e,"validation_origin",None) is _VALIDATION_ORIGIN
                 else {"error_code":"INVALID_RESPONSE"})
        print(json.dumps(receipt))
        sys.exit(1)
    except (Exception, SystemExit):
        print(json.dumps({"error_code": "INVALID_RESPONSE"}))
        sys.exit(1)
    if len(payload) > 8000:
        print(json.dumps({"error_code": "OUTPUT_LIMIT", "detail": "Request a smaller result."}))
        sys.exit(1)
    print(payload)

def main(argv):
    if argv in (["-h"], ["--help"]):
        print(__doc__)
    elif argv == ["health"]:
        fetch("/health", auth=False)
    elif len(argv) == 2 and argv[0] == "get":
        fetch(argv[1], auth=True)
    else:
        print(json.dumps({"error_code": "INPUT_INVALID"}))
        sys.exit(1)

if __name__ == "__main__":
    main(sys.argv[1:])
