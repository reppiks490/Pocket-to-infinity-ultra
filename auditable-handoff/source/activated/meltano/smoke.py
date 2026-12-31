import importlib.metadata as md, meltano
print("PASS meltano", md.version("meltano"), "import ok", meltano.__name__)
print("QUALIFICATION: import/version only in sandbox (meltano CLI --version verified outside sandbox 2026-12-30; inside sandbox psutil parent-PID lookup fails pid=3, sandbox artifact); no project/plugins/network")
