"""Local transport for an explicitly approved existing MCP provider process.
Never call with model-supplied commands. No shell, no auto-install or copied credentials.
"""
import json,os,queue,subprocess,threading,signal,time
from pathlib import Path
from pocket_executor import Refused,ProviderError,MAX_RESPONSE,canonical

class StdioTransport:
    def __init__(self,argv,cwd,timeout_s=20):
        if not isinstance(timeout_s,(int,float)) or not 0<timeout_s<=60:raise Refused("invalid bounded timeout")
        self.timeout_s=timeout_s
        if not isinstance(argv,list) or not argv or any(not isinstance(x,str) for x in argv):raise Refused("operator-provided argv required")
        if not Path(argv[0]).is_absolute() or not Path(argv[0]).is_file():raise Refused("use exact installed executable path")
        if not Path(cwd).is_absolute() or not Path(cwd).is_dir():raise Refused("use exact existing work directory")
        # Minimal environment. Existing authenticated provider hosts should supply their own transport.
        env={k:os.environ[k] for k in ("PATH","SYSTEMROOT","WINDIR","TEMP","TMP","TMPDIR","LANG","LC_ALL","HTTPS_PROXY","HTTP_PROXY","NO_PROXY","ALL_PROXY","SSL_CERT_FILE","SSL_CERT_DIR") if k in os.environ}
        self.process=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,shell=False,start_new_session=(os.name=="posix"))
        self.poisoned=False
        self.q=queue.Queue(maxsize=16)
        self.stop_reader=threading.Event()
        self.flight=threading.Lock();self.writer=None
        self._close_lock=threading.Lock();self._closed=False
        def enqueue(item):
            # A provider can flood stdout without waiting for the caller. Closing must
            # unblock a full queue rather than leak one daemon per dead connection.
            while not self.stop_reader.is_set():
                try:self.q.put(item,timeout=.05);return True
                except queue.Full:continue
            return False
        def reader():
            try:
                while not self.stop_reader.is_set():
                    line=self.process.stdout.readline(MAX_RESPONSE+1)
                    if not line:enqueue(None);return
                    if len(line)>MAX_RESPONSE:enqueue("OVERSIZE");return
                    if not enqueue(line):return
            except Exception:enqueue(None)
        self.reader=threading.Thread(target=reader,daemon=True);self.reader.start()
    def post(self,message,headers):
        if not self.flight.acquire(blocking=False):raise Refused("MCP transport is single-flight; concurrent request refused")
        try:return self._post(message)
        finally:self.flight.release()
    def _await_queue(self,q,deadline):
        # A different thread may explicitly close this connection while post is
        # waiting on either pipe. The reader intentionally stops enqueueing on
        # close, so a single long queue wait otherwise waits the entire deadline.
        while True:
            if self.stop_reader.is_set():
                raise ProviderError("MCP transport closed; do not retry blindly")
            remaining=deadline-time.monotonic()
            if remaining<=0:raise queue.Empty
            try:result=q.get(timeout=min(.05,remaining))
            except queue.Empty:continue
            if self.stop_reader.is_set():raise ProviderError("MCP transport closed; do not retry blindly")
            return result
    def _post(self,message):
        if self.poisoned or self.process.poll() is not None:raise ProviderError("MCP process unavailable; reopen reviewed connection")
        raw=canonical(message)+b"\n"
        if len(raw)>65536:raise Refused("request too large")
        deadline=time.monotonic()+self.timeout_s
        sent=queue.Queue(maxsize=1)
        def write():
            try:
                remaining=memoryview(raw)
                while remaining:
                    n=os.write(fd,remaining)
                    if n<=0:raise OSError("short pipe write")
                    remaining=remaining[n:]
                sent.put(True)
            except (BrokenPipeError,OSError):sent.put(False)
        # Install/start the writer atomically with respect to cleanup; otherwise
        # close may call join() on a Thread that has not started yet.
        with self._close_lock:
            if self.stop_reader.is_set():raise ProviderError("MCP transport closed; do not retry blindly")
            fd=self.process.stdin.fileno()
            self.writer=threading.Thread(target=write,daemon=True);self.writer.start()
        try:ok=self._await_queue(sent,deadline)
        except queue.Empty:
            self.close();raise ProviderError("MCP input timed out; closed transport; do not retry blindly") from None
        self.writer.join(timeout=.1)
        if not ok:
            self.close();raise ProviderError("MCP process input failed; closed transport")
        if "id" not in message:return 202,{},""
        # MCP providers may report progress or informational messages before the
        # matching response. Discard only narrowly known advisory notifications,
        # never server requests, tool-change signals or mismatched responses.
        notices=0;notice_bytes=0
        while True:
            try:line=self._await_queue(self.q,deadline)
            except queue.Empty:
                self.close();raise ProviderError("MCP response timed out; closed transport; do not retry blindly") from None
            if not isinstance(line,bytes):
                self.close();raise ProviderError("MCP process output ended or exceeded bound; closed transport")
            try:
                from security_boundary import parse_provider_json
                packet=parse_provider_json(line)
            except (ValueError,TypeError,UnicodeError):
                # Existing MCPClient remains responsible for refusing malformed
                # response envelopes and invalidating the session.
                break
            if not (isinstance(packet,dict) and packet.get("jsonrpc")=="2.0" and
                    set(packet)=={"jsonrpc","method","params"} and isinstance(packet["params"],dict) and
                    packet["method"] in ("notifications/progress","notifications/message")):break
            notices+=1;notice_bytes+=len(line)
            if notices>8 or notice_bytes>MAX_RESPONSE:
                self.close();raise ProviderError("MCP advisory notification limit; closed transport; do not retry blindly")
        try:return 200,{"Content-Type":"application/json"},line.decode("utf-8")
        except UnicodeError:
            self.close();raise ProviderError("invalid MCP output; closed transport") from None
    def close(self):
        # Serialize cleanup when explicit shutdown races with timeout/error.
        with self._close_lock:
            if self._closed:return
            self._close()
            self._closed=True
    def _close(self):
        self.poisoned=True;self.stop_reader.set()
        writing=self.writer is not None and self.writer.is_alive()
        # Do not wait for a blocked pipe to flush before terminating its reader.
        if not writing and self.process.stdin and not self.process.stdin.closed:
            try:self.process.stdin.close()
            except OSError:pass
        if self.process.poll() is None:
            try:self.process.wait(timeout=0 if writing else 1)
            except subprocess.TimeoutExpired:
                if os.name=="posix":
                    try:os.killpg(self.process.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                else:self.process.terminate()
                try:self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    if os.name=="posix":
                        try:os.killpg(self.process.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                    else:self.process.kill()
                    self.process.wait(timeout=3)
        if self.writer is not None:self.writer.join(timeout=.5)
        if self.process.stdin and not self.process.stdin.closed:
            try:self.process.stdin.close()
            except OSError:pass
        self.reader.join(timeout=.5)
        if not self.reader.is_alive() and self.process.stdout and not self.process.stdout.closed:self.process.stdout.close()
