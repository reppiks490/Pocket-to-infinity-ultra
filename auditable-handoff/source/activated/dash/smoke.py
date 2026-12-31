import importlib.metadata as md
from dash import Dash, html, dcc, Input, Output
app=Dash(__name__)
app.layout=html.Div([dcc.Input(id="i",value="hi"), html.Div(id="o")])
@app.callback(Output("o","children"), Input("i","value"))
def echo(v): return f"echo:{v}"
assert echo("x")=="echo:x"
client=app.server.test_client()
r=client.get("/")
assert r.status_code==200, r.status_code
print("PASS dash", md.version("dash"), "WSGI GET /", r.status_code, "callback", echo("x"))
print("QUALIFICATION: full offline Dash app + callback + WSGI test client; no server port opened")
