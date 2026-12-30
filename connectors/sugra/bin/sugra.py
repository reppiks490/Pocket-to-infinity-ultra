#!/usr/bin/env python3
"""Sugra API helper. Credential via dynamic_credentials surrogate only.
Usage:
  sugra.py health                      # unauthenticated system endpoint
  sugra.py get /api/v1/fred/series/GDP?limit=3   # authenticated read
Free tier: 50 requests/day. Be economical."""
import json, re, sys, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
try:
    from dynamic_credentials import add_surrogate_to_request, read_json_response
except ImportError:
    add_surrogate_to_request = read_json_response = None

BASE = "https://sugra.ai"
HOSTS = ["sugra.ai", "mcp.sugra.ai"]

class RedirectRefused(RuntimeError):
    pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RedirectRefused("redirect refused")

def fetch(path, auth):
    # Require a visible ASCII origin-relative path/query, without fragments.
    if (not isinstance(path, str) or not path.startswith("/") or path.startswith("//")
            or "#" in path or "\\" in path or any(not 33 <= ord(c) <= 126 for c in path)
            or re.search(r"%(?![0-9a-fA-F]{2})|%(?:[01][0-9a-fA-F]|7[fF])", path)):
        print(json.dumps({"error_code": "INVALID_PATH"}))
        sys.exit(1)
    req = urllib.request.Request(BASE + path, headers={"Accept": "application/json"})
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
            host_headers = [value for mapping in (req.headers, req.unredirected_hdrs)
                            for key, value in mapping.items() if key.casefold() == "host"]
            changed = (target() != expected_target or any(
                not isinstance(value, str) or value.lower() != expected_target[2].lower()
                for value in host_headers))
        except Exception:
            changed = True
        if changed:
            print(json.dumps({"error_code":"REQUEST_CHANGED"}))
            sys.exit(1)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=60) as r:
            try:
                payload = json.dumps(read_json_response(r), indent=1, ensure_ascii=True, allow_nan=False)
            except (urllib.error.URLError, OSError):
                raise
            except (Exception, SystemExit):
                # A host adapter may fail with diagnostic data or exit itself.
                print(json.dumps({"error_code": "INVALID_RESPONSE"}))
                sys.exit(1)
            if len(payload) > 8000:
                print(json.dumps({"error_code": "OUTPUT_LIMIT", "detail": "Request a smaller result."}))
                sys.exit(1)
            print(payload)
    except urllib.error.HTTPError as e:
        print(json.dumps({"http_status": e.code, "error_code": "RATE_LIMITED" if e.code == 429 else "HTTP_ERROR"}))
        e.close()
        sys.exit(1)
    except RedirectRefused:
        print(json.dumps({"error_code": "REDIRECT_REFUSED"}))
        sys.exit(1)
    except (urllib.error.URLError, OSError):
        print(json.dumps({"error_code": "TRANSPORT_UNAVAILABLE"}))
        sys.exit(1)
    except (ValueError, TypeError, RuntimeError):
        print(json.dumps({"error_code": "INVALID_RESPONSE"}))
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "health":
        fetch("/health", auth=False)
    elif len(sys.argv) == 3 and sys.argv[1] == "get":
        fetch(sys.argv[2], auth=True)
    else:
        raise SystemExit(__doc__)
