"""Transport for reviewed calculations shared between Atlas and the local runtime."""
from pathlib import Path
import subprocess

import offline_cli
from ultra.common import bounded_file, encode, parse, require, Refusal
from .lab_pins import BROWSER_SOURCES

HERE = Path(__file__).resolve().parent / "lab"
ENV = {"PATH":"/usr/local/bin:/usr/bin:/bin", "LANG":"C.UTF-8", "TZ":"UTC"}


def descriptors():
    return parse(bounded_file(HERE/"manifest.json", 2_000_000),2_000_000)


def browser_sources():
    return "\n".join(bounded_file(HERE/f,2_000_000).decode() for f in BROWSER_SOURCES)


def invoke(name, args):
    binary = offline_cli.node_runtime()
    require(binary,"A trusted local Node.js runtime is missing.")
    raw = encode({"route":name,"args":args})
    require(len(raw)<=530000,"Calculation input exceeds the local transport budget.")
    proc = subprocess.run(
        [binary,"--disable-proto=throw","--disallow-code-generation-from-strings",
         "--max-old-space-size=128",str(HERE/"runner.mjs")],
        input=raw,cwd=HERE,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
        timeout=15,check=False)
    response = parse(proc.stdout,4_010_000)
    if proc.returncode==3 and response.get("status")=="REFUSED":
        # The fixed runner only forwards trusted validation messages.
        raise Refusal(response.get("reason","Calculation refused."))
    require(proc.returncode==0 and response.get("route")==name and response.get("status")=="OK",
            "Local calculation unavailable.")
    return response["result"]
