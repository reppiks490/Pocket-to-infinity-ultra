import importlib.metadata as md, pkgutil
import arxiv_mcp_server
mods = [m.name for m in pkgutil.iter_modules(arxiv_mcp_server.__path__)]
assert mods, "no submodules"
print("PASS arxiv-mcp-server", md.version("arxiv-mcp-server"), "submodules", mods[:25])
print("QUALIFICATION: import/submodule-inspect only; MCP server not started, no arXiv network fetch")
