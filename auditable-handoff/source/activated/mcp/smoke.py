from mcp.server import MCPServer
m=MCPServer("u1-smoke")
@m.tool()
def add(a:int,b:int)->int: return a+b
print("PASS mcp MCPServer tool registered")
