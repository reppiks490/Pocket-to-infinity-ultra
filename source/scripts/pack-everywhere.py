"""Build one offline HTML with the exact verified desktop download, standalone zipapps and source selections.
Run after scripts/build.sh with the trusted local build output.
"""
import argparse
import base64
import hashlib
import io
import json
import tempfile
from pathlib import Path
import struct
import sys
import zipfile

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/"portable"))
from Verify import verify_archive


def sha(b):
    return hashlib.sha256(b).hexdigest()


def verified_output(res):
    raw=base64.b64decode(res["file"]["base64"],validate=True)
    assert len(raw)==res["bytes"] and sha(raw)==res["sha256"]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
    return dict(name=res["file"]["name"],sha256=res["sha256"],bytes=len(raw),data=res["file"]["base64"])


def build(archive,out):
    raw=archive.read_bytes()
    verify_archive(archive,sha(raw))
    documents={}
    with tempfile.TemporaryDirectory(prefix="Pocket offline ") as temp:
        root=Path(temp)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            z.extractall(root)
            for label in ("Pocket-Galaxy.html","Pocket-Atlas.html"):
                info=z.getinfo(label)
                assert info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                start=info.header_offset+30+sum(struct.unpack_from("<HH",raw,info.header_offset+26))
                documents[label]=dict(start=start,length=info.compress_size,compressed=bool(info.compress_type),
                                      sha256=sha(z.read(label)),bytes=info.file_size,name=label)
        sys.path.insert(0,str(root/"source"/"execution-bridge"))
        from pocket_executor import Executor
        from lab_core import TOOLS
        from lab_rea import audits
        from lab_capsules import portable,export_tool
        from lab_archive import _pins,source_zip
        e=Executor(http=lambda *_:(_ for _ in ()).throw(AssertionError("no network")))
        tools={}
        for route in sorted(TOOLS):
            if not portable(route):
                continue
            op=TOOLS[route]
            tools[route]={**verified_output(export_tool(route)), "description":op.description,"example":op.example}
        sources={repo:verified_output(source_zip(repo)) for repo in sorted(_pins())}
        rows=json.loads((root/"ROUTE-INVENTORY.json").read_bytes())["routes"]
        kit=dict(format="pocket-offline-kit/1",tools=tools,sources=sources,projects=audits(),
                 desktop=dict(name="Pocket-Portable.zip",data=base64.b64encode(raw).decode("ascii"),
                              sha256=sha(raw),bytes=len(raw)),documents=documents,
                 portable_count=sum(r["kind"]=="local_compute" for r in rows),
                 public_plans=[{"route":r["route"],"description":r["description"]} for r in rows if r["kind"]=="public_read"])
        assert all(e.routes[n].kind=="local_compute" for n in tools)
        page=(root/"Pocket-Workbench.html").read_text()
    marker='<!--POCKET_KIT-->'
    assert page.count(marker)==1
    data=json.dumps(kit,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    page=page.replace(marker,'<script type="application/json" id="offline-kit">'+data+'</script>')
    out.write_text(page)
    report=dict(archive_sha256=kit["desktop"]["sha256"],page_sha256=sha(out.read_bytes()),page_bytes=out.stat().st_size,
                standalone_exports=len(tools),source_archives=len(sources),projects=len(kit["projects"]),
                portable_tools=kit["portable_count"],public_plans=len(kit["public_plans"]))
    print(json.dumps(report))
    folder=out.parent/"evidence"
    folder.mkdir(exist_ok=True)
    report.update(export_sha256={n:r["sha256"] for n,r in tools.items()},source_sha256={n:r["sha256"] for n,r in sources.items()})
    (folder/"everywhere.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("--archive",type=Path,default=BASE/"build-galaxy/pocket.zip")
    args.add_argument("--output",type=Path,default=BASE/"build-galaxy/Pocket-Everywhere.html")
    options=args.parse_args()
    build(options.archive,options.output)

