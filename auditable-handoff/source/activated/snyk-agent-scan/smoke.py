import importlib.metadata as md, pkgutil, subprocess, sys, os
dist=md.distribution("snyk-agent-scan")
tops=sorted({str(f).split("/")[0] for f in (dist.files or []) if str(f).endswith(".py")})
print("PASS snyk-agent-scan", md.version("snyk-agent-scan"), "top modules", tops[:20])
print("QUALIFICATION: import/distribution-inspect only; scan requires Snyk token/network, not run")
