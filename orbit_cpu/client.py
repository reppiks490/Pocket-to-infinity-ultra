"""Small, local MCP client for the bundled pilot. No external server dispatch."""
import os
from pathlib import Path
import selectors
import subprocess
import sys
import tempfile
import time
from ultra.common import require,encode,parse,digest,Refusal
from orbit.flow import checked_path

ROOT=Path(__file__).resolve().parents[1]
LIMIT=8_300_000


class Pilot:
    """One stdio session with a local, known Python entry point."""
    def __enter__(self):
        self.temp=tempfile.TemporaryDirectory(prefix="pocket-local-")
        clean={"PATH":os.environ["PATH"],"LANG":"C.UTF-8","TZ":"UTC",
               "HOME":self.temp.name,"TMPDIR":self.temp.name}
        self.sequence=self.sent=self.received=0
        self.proc=subprocess.Popen([sys.executable,"-IBS",str(ROOT/"pocket.py"),"pilot","serve"],
            cwd=self.temp.name,env=clean,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
            bufsize=0)
        try:
            data=self.rpc("initialize",dict(protocolVersion="2025-06-18",capabilities={},
                          clientInfo=dict(name="pocket-local-cpu",version="1")))
            require(data["protocolVersion"]=="2025-06-18")
            self.rpc("notifications/initialized",{},True)
            found={x["name"] for x in self.rpc("tools/list",{})["tools"]}
            require({"pocket_guide","pocket_apply","pocket_result","pocket_forget","pocket_question"}<=found)
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait(timeout=5)
        self.proc.stdout.close()
        self.temp.cleanup()

    def __exit__(self,*_):
        self.close()

    def rpc(self,method,params,notification=False):
        self.sequence+=1
        msg=dict(jsonrpc="2.0",method=method,params=params)
        if not notification:
            msg["id"]=self.sequence
        data=encode(msg)+b"\n"
        require(len(data)<=524288,"MCP request exceeds 512 KiB.")
        self.sent+=len(data)
        end=time.monotonic()+105
        fd=self.proc.stdin.fileno()
        with selectors.DefaultSelector() as sel:
            sel.register(fd,selectors.EVENT_WRITE)
            offset=0
            while offset<len(data):
                require(sel.select(max(0,end-time.monotonic())),"MCP write timed out.")
                n=os.write(fd,data[offset:offset+4096])
                require(n>0)
                offset+=n
            if notification:
                return None
            sel.unregister(fd)
            out=self.proc.stdout.fileno()
            sel.register(out,selectors.EVENT_READ)
            reply=bytearray()
            while not reply.endswith(b"\n"):
                require(sel.select(max(0,end-time.monotonic())),"MCP read timed out.")
                chunk=os.read(out,65536)
                require(chunk and len(reply)+len(chunk)<=LIMIT,"Incomplete or excessive MCP frame.")
                reply.extend(chunk)
        self.received+=len(reply)
        value=parse(bytes(reply),LIMIT)
        require(value.get("jsonrpc")=="2.0" and type(value.get("id")) is int and
                value["id"]==self.sequence and "result" in value and "error" not in value,
                "Unexpected local reply.")
        return value["result"]

    def call(self,name,args,allow_error=False):
        out=self.rpc("tools/call",dict(name=name,arguments=args))
        content=out.get("content")
        require(type(out.get("isError")) is bool and type(content) is list and len(content)==1 and
                content[0].get("type")=="text","Invalid local content.")
        reply=parse(content[0]["text"],LIMIT)
        require(type(reply) is dict and (allow_error or not out["isError"]),"Local tool refused request.")
        return reply

    def review(self,request):
        require(type(request) is dict and {"task","inputs","path"}<=request.keys()<=
                {"task","inputs","path","focus"},"Provide task, inputs and a result path.")
        checked_path(request["path"])
        query={k:v for k,v in request.items() if k!="path"}
        plan=self.call("pocket_guide",query)
        require(plan.get("executed")==0 and plan.get("permission","local_compute")=="local_compute")
        if plan["status"]=="PLANNED":
            plan["path"]=request["path"]
            plan["review_sha256"]=digest(["pocket.numeric.1",request,plan["plan_sha256"]])
        return plan

    def compute(self,request,approved,request_id):
        """A digest binds input, target field, plan and task across CLI invocations."""
        plan=self.review(request)
        require(plan["status"]=="PLANNED" and approved==plan["review_sha256"],"Review this exact task first.")
        return self.selected(plan,request["path"],request_id)

    def review_text(self,question):
        require(type(question) is str and 1<=len(question)<=4096,"Use one short question.")
        plan=self.call("pocket_question",dict(questions=[question],include_inputs=True,budget=65536))
        require(plan.get("executed")==0)
        if plan["status"]=="PLANNED":
            item=plan["questions"][0]
            require(plan["permission"]=="local_compute" and len(plan["questions"])==1 and
                    digest(question)==item["question_sha256"] and digest(plan["inputs"])==plan["input_sha256"]
                    and item["path"]==["answers",0,"value"],"Unexpected question binding.")
            plan["focus"]=item["route"]
            plan["path"]=item["path"]
            plan["review_sha256"]=digest(["pocket.plain.1",question,plan["plan_sha256"],item])
        return plan

    def compute_text(self,question,approved,request_id):
        plan=self.review_text(question)
        require(plan["status"]=="PLANNED" and plan["review_sha256"]==approved,"Review this exact task first.")
        selected=self.selected(plan,plan["path"],request_id)
        item=plan["questions"][0]
        return dict(selected,question_sha256=item["question_sha256"],unit=item["unit"],
                    assumptions=item["assumptions"],field=item["field"])

    def selected(self,plan,path,request_id):
        base=self.call("pocket_apply",dict(plan_sha256=plan["plan_sha256"],request_id=request_id,
                       execute_authorized=True,budget=2048))
        require(base["status"]=="EXECUTED" and base["plan_sha256"]==plan["plan_sha256"] and
                base["request_id"]==request_id,"Calculation failed.")
        selected=self.call("pocket_result",dict(request_id=request_id,result_sha256=base["result_sha256"],
                           path=path,budget=2048))
        require(selected["status"]=="READ" and selected["path"]==path and
                selected["request_id"]==request_id and selected["result_sha256"]==base["result_sha256"] and
                len(encode(selected["value"]))==selected["node_bytes"] and
                digest(selected["value"])==selected["node_sha256"],"Select one smaller, verified result field.")
        return dict(selected,focus=plan["focus"],plan_sha256=base["plan_sha256"],
                    steps=len(plan["steps"]),replayed=base["replayed"])

    def forget(self,plan):
        return self.call("pocket_forget",dict(plan_sha256=plan["plan_sha256"]))
