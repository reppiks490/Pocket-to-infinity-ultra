"""Pinned, local-only desktop startup/HTTP validation; never opens browser."""
import http.client,json,sys,threading
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parent))
from Verify import verify_dir,ishash,req

def desktop_smoke(root,pin):
    req(ishash(pin),"Independent manifest pin required")
    root=Path(root).resolve()
    verify_dir(root,pin)
    # Child process runs this fixed, verified script from the same extraction.
    import subprocess,os
    env={k:os.environ[k] for k in ("PATH","SYSTEMROOT","WINDIR","TEMP","TMP","TMPDIR","LANG","LC_ALL") if k in os.environ}
    proc=subprocess.run([sys.executable,"-I","-B",str(root/"DesktopSmoke.py"),pin],cwd=root,env=env,text=True,capture_output=True,encoding="utf-8",timeout=30,check=True)
    req(len(proc.stdout)<16000,"Desktop output cap")
    out=json.loads(proc.stdout)
    req(out.get("desktop_smoke")=="PASSED","Desktop smoke failed")
    verify_dir(root,pin)
    return out

def run(pin):
    root=Path(__file__).resolve().parent
    req(ishash(pin),"Independent manifest pin required")
    verify_dir(root,pin)
    import Launch
    checks=[]
    with Launch.make_server() as server:
        req(server.server_address[0]=="127.0.0.1","Loopback bind required")
        # Only local calculation; refuse all external routes in the test harness.
        def forbidden(*a,**kw):raise AssertionError("Unexpected external network")
        server.executor.http=forbidden
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url=urlsplit(server.origin);base={"Host":server.authority,"Origin":server.origin}
            auth=dict(base,**{"X-Pocket-Token":server.token,"Content-Type":"application/json"})
            data=json.dumps({"route":"math.summary","arguments":{"values":[2,4,6]}})
            def request(method,path,headers,body=None):
                conn=http.client.HTTPConnection(url.hostname,url.port,timeout=5)
                try:
                    conn.request(method,path,body=body,headers=headers)
                    r=conn.getresponse();return r.status,dict(r.getheaders()),r.read()
                finally:conn.close()
            def check(label,status,want,body=None):
                req(status==want,label+" wrong status")
                if body is not None:req(json.loads(body).get("attempted") is False,label+" attempted")
                checks.append(label)
            s,h,b=request("GET","/",base);check("desktop-page",s,200)
            req(h.get("Cache-Control")=="no-store" and h.get("X-Frame-Options")=="DENY" and b"frame-ancestors 'none'" in h.get("Content-Security-Policy","").encode(),"Missing desktop security headers")
            req(server.token.encode() in b and b"__POCKET_LOCAL_TOKEN__" not in b,"Token marker not replaced")
            checks.append("security-headers-token")
            s,h,b=request("POST","/api/local-execute",auth,data);check("local-execute",s,200)
            req(json.loads(b)["result"]["mean"]==4,"Wrong actual calculation")
            for label,headers in [
              ("missing-token",dict(base,**{"Content-Type":"application/json"})),
              ("wrong-token",dict(auth,**{"X-Pocket-Token":"wrong"})),
              ("wrong-origin",dict(auth,Origin="https://other.invalid")),
              ("wrong-host",dict(auth,Host="other.invalid")),
              ("cross-site",dict(auth,**{"Sec-Fetch-Site":"cross-site"})),
            ]:
                s,h,b=request("POST","/api/local-execute",headers,data);check(label,s,403,b)
            s,h,b=request("POST","/api/local-execute",auth,'{"route":"github.push","arguments":{}}');check("unbound-write",s,404,b)
            s,h,b=request("POST","/api/local-execute",auth,"{");check("malformed-json",s,400,b)
            s,h,b=request("POST","/api/local-execute",dict(auth,**{"Content-Type":"text/plain"}),data);check("wrong-content-type",s,415,b)
            s,h,b=request("POST","/unknown",auth,data);check("unknown-path",s,404,b)
            s,h,b=request("POST","/api/local-execute",auth,"x"*65537);check("oversize",s,413,b)
            s,h,b=request("POST","/api/local-execute",auth,'{"route":"math.summary","arguments":{}}');check("invalid-arguments",s,400,b)
        finally:
            server.shutdown();thread.join(timeout=5)
            req(not thread.is_alive(),"Desktop thread failed to stop")
    verify_dir(root,pin)
    return {"desktop_smoke":"PASSED","platform":sys.platform,"checks":checks,"external_provider_calls":0,"browser_opened":False,"host_installation_verified":False}
if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    if len(sys.argv)!=2:raise SystemExit("Expected independently trusted manifest SHA-256")
    print(json.dumps(run(sys.argv[1]),allow_nan=False))
