"""Bounded incremental JSON projection for reviewed PyPI /info and Simple Index metadata only."""
import codecs,json,re,time,math,http.client,socket,threading
from contextlib import closing
class ProjectionError(RuntimeError):pass
NUMBER=re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?")
MAX_EXACT_INTEGER=9007199254740991
MAX_PROJECTED_KEY_BYTES=2_000_000
WS=" \t\r\n"
PUNCT="{}[],:"
SKIP_STRING_SPECIAL=re.compile(r'["\\\x00-\x1f]')
def fail(reason="Invalid streamed JSON"):raise ProjectionError(reason)
def strict_object(pairs):
    out={}
    for k,v in pairs:
        if k in out:fail("Duplicate selected JSON key")
        out[k]=v
    return out
class ProjectedJSON:
    def __init__(self,pick,max_retained=2_000_000,max_depth=64,top_level=False):
        self.top_level=top_level
        self.pick=set(pick);self.max=max_retained;self.depth=max_depth
        self.stack=[];self.done=False;self.result={};self.seen_info=False
        self.collect=None;self.collect_key=None;self.retained=0;self.retained_bytes=0
        self.lex=None;self.buf=[];self.keep=False;self.escape=False;self.hex=0;self.hex_value=0;self.high_pending=False
        self.key_budget=0;self.key_token=False;self.token_bytes=0;self.selected_token=False
    def value_mode(self):
        if not self.stack:return "info" if self.top_level else "root"
        f=self.stack[-1]
        if f["phase"] not in ("value","value_or_end"):return None
        if f["mode"]=="root" and f.get("key")=="info":return "info"
        if f["mode"]=="info" and f.get("key") in self.pick:return "selected"
        return f["mode"] if f["mode"]=="selected" else "skip"
    def retain_string(self):
        return self.collect is not None or self.value_mode()=="selected" or bool(self.stack and self.stack[-1]["phase"] in ("key","key_or_end") and self.stack[-1]["mode"] in ("root","info","selected"))
    def append_char(self,c):
        if self.keep:
            cp=ord(c);size=1 if cp<128 else 2 if cp<2048 else 3 if cp<65536 else 4
            self.token_bytes+=size
            limit=min(self.max,393218 if self.key_token else self.max)
            if self.selected_token:limit=min(limit,self.max-self.retained_bytes)
            if self.token_bytes>limit:fail("Selected token byte bound exceeded")
            self.buf.append(c)
    def complete(self):
        if not self.stack:self.done=True;return
        f=self.stack[-1]
        if f["phase"] not in ("value","value_or_end"):fail()
        if f["mode"]=="info" and self.collect is not None:
            raw="".join(self.collect)
            try:
                v=json.loads(raw,object_pairs_hook=strict_object,parse_constant=lambda _:fail())
                json.dumps(v,ensure_ascii=False,allow_nan=False).encode("utf-8")
            except (ValueError,UnicodeError,RecursionError):fail("Invalid selected JSON value")
            self.result[self.collect_key]=v;self.collect=None;self.collect_key=None
        f["phase"]="comma_or_end"
    def token(self,kind,raw):
        if self.done:fail("Trailing JSON data")
        f=self.stack[-1] if self.stack else None
        mode=self.value_mode()
        if mode=="selected" and self.collect is None:
            self.collect=[];self.collect_key=f["key"]
        if self.collect is not None:
            if raw is None:fail()
            if kind=="atom" and raw not in ("true","false","null"):
                try:n=float(raw)
                except (ValueError,OverflowError):fail("Unsafe selected number")
                if not math.isfinite(n) or abs(n)>MAX_EXACT_INTEGER or n==0 and re.search(r"[1-9]",re.split(r"[eE]",raw,1)[0]):fail("Unsafe selected number")
            # Strings were charged incrementally; atom/punctuation tokens are ASCII.
            self.retained_bytes+=self.token_bytes if kind=="string" else len(raw)
            if self.retained_bytes>self.max or len(self.collect)>=200000:fail("Selected metadata byte bound exceeded")
            self.collect.append(raw);self.retained+=len(raw)
        if f and f["phase"] in ("key","key_or_end"):
            if kind=="}" and f["phase"]=="key_or_end":self.stack.pop();self.complete();return
            if kind!="string":fail("JSON object key required")
            if f["mode"]!="skip":
                try:k=json.loads(raw)
                except (ValueError,TypeError):fail()
                try:key_bytes=len(k.encode("utf-8","strict"))
                except UnicodeError:fail("Invalid projected key Unicode")
                if key_bytes>65536:fail("JSON key exceeds bound")
                self.key_budget+=key_bytes+64
                if self.key_budget>MAX_PROJECTED_KEY_BYTES:fail("Projected key memory budget exceeded")
                if k in f["seen"]:fail("Duplicate projected JSON key")
                f["seen"].add(k)
                if len(f["seen"])>100000:fail("Projected key count exceeds bound")
                f["key"]=k
            f["phase"]="colon";return
        if f and f["phase"]=="colon":
            if kind!=":":fail("JSON colon required")
            f["phase"]="value";return
        if f and f["phase"]=="comma_or_end":
            if kind==("}" if f["type"]=="object" else "]"):self.stack.pop();self.complete();return
            if kind!=",":fail("JSON comma required")
            f["phase"]="key" if f["type"]=="object" else "value";return
        if f and f["phase"]=="value_or_end" and kind=="]":
            self.stack.pop();self.complete();return
        if mode is None:fail()
        if mode in ("root","info") and kind!="{":fail("Expected metadata object")
        if mode=="info":self.seen_info=True
        if kind in ("{","["):
            if len(self.stack)>=self.depth:fail("JSON nesting exceeds bound")
            self.stack.append({"type":"object" if kind=="{" else "array","phase":"key_or_end" if kind=="{" else "value_or_end","mode":mode,"seen":set()})
            return
        if kind not in ("string","atom"):fail("JSON value required")
        self.complete()
    def atom(self):
        raw="".join(self.buf)
        if raw not in ("true","false","null") and not NUMBER.fullmatch(raw):fail("Invalid JSON atom")
        self.lex=None;self.buf=[];self.token("atom",raw)
    def feed(self,text):
        i=0
        while i<len(text):
            # Only discarded unescaped string runs are skipped. Quotes,
            # backslashes and every JSON-forbidden control still hit the lexer.
            if self.lex=="string" and not self.keep and not self.escape and not self.hex and not self.high_pending:
                special=SKIP_STRING_SPECIAL.search(text,i)
                if special is None:return
                i=special.start()
            c=text[i];i+=1
            if self.lex=="string":
                self.append_char(c)
                if self.hex:
                    if c not in "0123456789abcdefABCDEF":fail("Invalid unicode escape")
                    self.hex_value=self.hex_value*16+int(c,16);self.hex-=1
                    if not self.hex:
                        unit=self.hex_value
                        if self.high_pending:
                            if not 0xDC00<=unit<=0xDFFF:fail("Invalid Unicode surrogate pair")
                            self.high_pending=False
                        elif 0xD800<=unit<=0xDBFF:self.high_pending=True
                        elif 0xDC00<=unit<=0xDFFF:fail("Invalid Unicode surrogate pair")
                elif self.escape:
                    self.escape=False
                    if c=="u":self.hex=4;self.hex_value=0
                    elif self.high_pending:fail("Invalid Unicode surrogate pair")
                    elif c not in '"\\/bfnrt':fail("Invalid JSON escape")
                elif self.high_pending and c!="\\":fail("Invalid Unicode surrogate pair")
                elif c=="\\":self.escape=True
                elif c=='"':
                    raw="".join(self.buf) if self.keep else None
                    self.lex=None;self.buf=[];self.token("string",raw)
                elif ord(c)<32:fail("Invalid JSON string character")
                continue
            if self.lex=="atom":
                if c not in WS+PUNCT:
                    self.buf.append(c)
                    if len(self.buf)>128:fail("JSON atom exceeds bound")
                    continue
                self.atom()
            if c in WS:continue
            if c in PUNCT:self.token(c,c)
            elif c=='"':
                self.lex="string";self.keep=self.retain_string();self.buf=[];self.escape=False;self.hex=0;self.hex_value=0;self.high_pending=False
                self.key_token=bool(self.keep and self.stack and self.stack[-1]["phase"] in ("key","key_or_end"));self.token_bytes=0;self.selected_token=self.collect is not None or self.value_mode()=="selected";self.append_char(c)
            elif c in "-0123456789tfn":
                self.lex="atom";self.buf=[c]
            else:fail("Invalid JSON token")
    def finish(self):
        if self.lex=="atom":self.atom()
        if self.lex or not self.done or self.stack or not self.seen_info or not self.result:fail("Incomplete or missing PyPI metadata")
        try:
            if len(json.dumps(self.result,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8"))>self.max:fail("Projected output exceeds bound")
        except (ValueError,UnicodeError):fail()
        return self.result
class FDAProjectedJSON(ProjectedJSON):
    """Reviewed /results list and one openfda metadata subobject; no clinical text."""
    def __init__(self,pick,limit,max_retained=2_000_000):
        if type(limit) is not int or not 1<=limit<=5 or not pick or any(k.count(".")>1 or ("." in k and not k.startswith("openfda.")) for k in pick):fail("Invalid reviewed FDA projection")
        super().__init__([k for k in pick if "." not in k],max_retained)
        self.nested={k.split(".",1)[1] for k in pick if k.startswith("openfda.")}
        self.rows=[];self.limit=limit;self.seen_rows=False
    def value_mode(self):
        if not self.stack:return "root"
        f=self.stack[-1]
        if f["phase"] not in ("value","value_or_end"):return None
        if f["mode"]=="root" and f.get("key")=="results":return "rows"
        if f["mode"]=="rows":return "info" if len(self.rows)<self.limit else "skip"
        if f["mode"]=="info" and f.get("key")=="openfda" and self.nested:return "openfda"
        if f["mode"]=="openfda" and f.get("key") in self.nested:return "selected"
        if f["mode"]=="root":return "skip"
        return super().value_mode()
    def retain_string(self):
        return super().retain_string() or bool(self.stack and self.stack[-1]["mode"]=="openfda" and self.stack[-1]["phase"] in ("key","key_or_end"))
    def token(self,kind,raw):
        mode=self.value_mode()
        if mode=="rows":
            if kind!="[":fail("Expected FDA result array")
            self.seen_rows=True
        if mode=="openfda" and kind!="{":fail("Expected FDA identification metadata object")
        super().token(kind,raw)
    def complete(self):
        if self.stack:
            f=self.stack[-1]
            if f["mode"]=="openfda" and self.collect is not None:
                try:
                    v=json.loads("".join(self.collect),object_pairs_hook=strict_object,parse_constant=lambda _:fail())
                    json.dumps(v,ensure_ascii=False,allow_nan=False).encode("utf-8")
                except (ValueError,UnicodeError,RecursionError):fail("Invalid selected JSON value")
                self.result.setdefault("openfda",{})[self.collect_key]=v
                self.collect=None;self.collect_key=None
            if f["mode"]=="rows" and len(self.rows)<self.limit:
                if not self.result:fail("FDA record lacks reviewed metadata")
                self.rows.append(self.result);self.result={}
        super().complete()
    def finish(self):
        if self.lex=="atom":self.atom()
        if self.lex or not self.done or self.stack or not self.seen_rows:fail("Incomplete or missing FDA results")
        if len(json.dumps(self.rows,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8"))>self.max:fail("Projected FDA output exceeds bound")
        return self.rows
# Reviewed abbreviated npm packument: retain the version map's keys only.
NPM_VERSION=re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?",re.ASCII)
def npm_index_result(data):
    if not isinstance(data,dict) or not isinstance(data.get("name"),str) or not data["name"] or len(data["name"])>180:fail("Missing npm package identity")
    versions=data.get("versions");tags=data.get("dist-tags")
    if isinstance(versions,dict):
        if any(not isinstance(v,dict) for v in versions.values()):fail("Malformed npm version metadata")
        versions=list(versions)
    if not isinstance(versions,list) or not 1<=len(versions)<=20000 or any(not isinstance(v,str) or len(v)>180 or not NPM_VERSION.fullmatch(v) for v in versions):fail("Invalid or excessive npm version index")
    known=set(versions)
    if len(known)!=len(versions) or not isinstance(tags,dict) or len(tags)>100 or any(not isinstance(k,str) or not 1<=len(k)<=180 or not isinstance(v,str) or v not in known for k,v in tags.items()):fail("Invalid npm tags or version keys")
    result={"name":data["name"],"dist-tags":tags,"versions":sorted(versions)}
    if "modified" in data:
        if not isinstance(data["modified"],str) or len(data["modified"])>80:fail("Invalid npm modification stamp")
        result["modified"]=data["modified"]
    return result
class NPMProjectedJSON(ProjectedJSON):
    def __init__(self,pick,max_retained=2_000_000):
        if set(pick)!={"name","dist-tags","modified","versions"}:fail("Invalid reviewed npm projection")
        super().__init__([k for k in pick if k!="versions"],max_retained,top_level=True)
        self.versions=[];self.seen_versions=False
    def value_mode(self):
        if self.stack:
            f=self.stack[-1]
            if f["phase"] in ("value","value_or_end") and f["mode"]=="info" and f.get("key")=="versions":return "versions"
        return super().value_mode()
    def retain_string(self):
        return super().retain_string() or bool(self.stack and self.stack[-1]["mode"]=="versions" and self.stack[-1]["phase"] in ("key","key_or_end"))
    def token(self,kind,raw):
        f=self.stack[-1] if self.stack else None
        if self.value_mode()=="versions":
            if kind!="{":fail("Expected npm version map")
            self.seen_versions=True
        if f and f["mode"]=="versions":
            if f["phase"] in ("key","key_or_end") and kind=="string":
                try:v=json.loads(raw)
                except (TypeError,ValueError):fail("Invalid npm version key")
                if not isinstance(v,str) or len(v)>180 or not NPM_VERSION.fullmatch(v) or len(self.versions)>=20000:fail("Invalid or excessive npm version index")
                self.versions.append(v)
            elif f["phase"]=="value" and kind!="{":fail("Malformed npm version metadata")
        super().token(kind,raw)
    def finish(self):
        result=super().finish()
        if not self.seen_versions:fail("Missing npm version map")
        result=npm_index_result({**result,"versions":self.versions})
        if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8"))>self.max:fail("Projected npm output exceeds bound")
        return result

def bounded_http_chunks(reader,*,deadline,max_bytes):
    """Single owned-response transport policy for all reviewed JSON reads."""
    total=0
    expected=None;timer=None;finished=threading.Event()
    try:
        read=reader.read
        if isinstance(reader,http.client.HTTPResponse):
            # CPython urllib returns this HTTP response. Content-Length is raw-byte
            # framing; a syntactically complete JSON prefix is not a complete body.
            length=reader.getheader("Content-Length");transfer=reader.getheader("Transfer-Encoding")
            # urllib does not decode Content-Encoding; CPython only recognizes
            # a single chunked transfer coding. Other claims cannot be verified.
            encoding=reader.getheader("Content-Encoding")
            if transfer is not None and transfer.strip().lower()!="chunked":fail("Unsupported HTTP transfer encoding")
            if encoding is not None and encoding.strip().lower()!="identity":fail("Unsupported HTTP content encoding")
            if length is not None:
                if transfer is not None or not re.fullmatch(r"[0-9]{1,16}",length):fail("Invalid stream framing")
                expected=int(length)
                if expected>max_bytes:fail("Stream transport bound exceeded")
            remaining=deadline-time.monotonic()
            if remaining<=0:fail("Stream deadline exceeded")
            sock=getattr(getattr(getattr(reader,"fp",None),"raw",None),"_sock",None)
            if sock is None:fail("HTTP transport cannot enforce absolute deadline")
            def interrupt():
                if not finished.is_set():
                    try:sock.shutdown(socket.SHUT_RDWR)
                    except OSError:pass
            # Python socket inactivity timeouts alone permit a slow drip to
            # extend an HTTP read. Interrupt only this response's owned socket.
            timer=threading.Timer(remaining,interrupt);timer.daemon=True;timer.start()
            read=reader.read1
        while True:
            if time.monotonic()>deadline:fail("Stream deadline exceeded")
            chunk=read(65536)
            if not chunk:break
            total+=len(chunk)
            if total>max_bytes or expected is not None and total>expected:fail("Stream transport bound exceeded")
            yield chunk
        if expected is not None and total!=expected:fail("Incomplete HTTP response body")
        if time.monotonic()>deadline:fail("Stream deadline exceeded")
    except (OSError,UnicodeError,ValueError,TypeError,http.client.HTTPException):raise ProjectionError("Invalid or interrupted HTTP response stream") from None
    finally:
        finished.set()
        if timer is not None:timer.cancel()

def read_bounded_bytes(reader,*,deadline,max_bytes):
    with closing(bounded_http_chunks(reader,deadline=deadline,max_bytes=max_bytes)) as chunks:
        return b"".join(chunks)

def read_pypi_info(reader,pick,*,deadline,max_bytes=64*1024*1024,max_retained=2_000_000,top_level=False,list_limit=None,npm_index=False):
    parser=NPMProjectedJSON(pick,max_retained) if npm_index else FDAProjectedJSON(pick,list_limit,max_retained) if list_limit is not None else ProjectedJSON(pick,max_retained,top_level=top_level);decoder=codecs.getincrementaldecoder("utf-8")("strict");total=0
    try:
        with closing(bounded_http_chunks(reader,deadline=deadline,max_bytes=max_bytes)) as chunks:
            for chunk in chunks:
                total+=len(chunk)
                # Match Worker decode/parse granularity even for a reader that
                # returns more than the requested read size.
                for offset in range(0,len(chunk),65536):
                    if time.monotonic()>deadline:fail("Stream deadline exceeded")
                    parser.feed(decoder.decode(chunk[offset:offset+65536]))
        parser.feed(decoder.decode(b"",final=True))
        if time.monotonic()>deadline:fail("Stream deadline exceeded")
        result=parser.finish()
        if time.monotonic()>deadline:fail("Stream deadline exceeded")
        return result,{"bytes":total,"retained_chars":parser.retained}
    except (UnicodeError,ValueError,TypeError):raise ProjectionError("Invalid or interrupted projected JSON stream") from None
