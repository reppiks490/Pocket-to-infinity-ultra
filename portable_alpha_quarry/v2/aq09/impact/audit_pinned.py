"""Static restricted spreadsheet reference auditor. Never evaluates expressions."""
import json, sys, re, math
MAX_BYTES=262144
MAX_CELLS=256
MAX_RANGE=256
MAX_EDGES=8192
SHEET=r"[A-Za-z_][A-Za-z0-9_]{0,31}"
CELL=r"\$?[A-Za-z]{1,3}\$?[1-9][0-9]{0,6}"
REF=rf"(?:(?:{SHEET})!)?{CELL}"
LEX=re.compile(rf"(?P<ref>{REF})(?![A-Za-z0-9_])|(?P<num>(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)|(?P<name>{SHEET})|(?P<op>[+*/^(),:-])")
class Invalid(ValueError): pass
def parse_addr(txt):
    if not re.fullmatch(CELL,txt): raise Invalid("invalid_cell")
    a,b=re.fullmatch(r"([A-Z]+)([0-9]+)",txt.replace("$","").upper()).groups()
    col=0
    for c in a: col=col*26+ord(c)-64
    row=int(b)
    if not (1<=col<=16384 and 1<=row<=1048576): raise Invalid("address_out_of_bounds")
    return col,row
def addr(col,row):
    s=""
    while col: col,r=divmod(col-1,26);s=chr(65+r)+s
    return s+str(row)
def qref(token,sheet):
    if "!" in token: sheet,token=token.split("!")
    return sheet.lower(),*parse_addr(token)
def display(r):return r[0]+"!"+addr(r[1],r[2])
class Parser:
    def __init__(self,s,sheet):
        self.refs=set();self.i=0;self.t=[];self.sheet=sheet
        if not isinstance(s,str) or not s.startswith("="):raise Invalid("unsupported_expression")
        if len(s)>2048:raise Invalid("formula_limit")
        if "[" in s or "]" in s:raise Invalid("external_or_structured_reference")
        if "#REF!" in s.upper():raise Invalid("explicit_broken_reference")
        p=1
        while p<len(s):
            if s[p] in " \t":p+=1;continue
            m=LEX.match(s,p)
            if not m:raise Invalid("unsupported_expression")
            self.t.append((m.lastgroup,m.group()));p=m.end()
            if len(self.t)>256:raise Invalid("formula_limit")
    def peek(self):return self.t[self.i] if self.i<len(self.t) else ("","")
    def take(self,x=None):
        k,v=self.peek()
        if not k or (x is not None and v!=x):raise Invalid("unsupported_expression")
        self.i+=1;return k,v
    def expr(self,level=0,minp=0):
        if level>32:raise Invalid("depth_limit")
        k,v=self.peek()
        if v in ("+","-"):self.take();self.expr(level+1,4)
        elif v=="(":self.take();self.expr(level+1);self.take(")")
        elif k=="num":
            self.take()
            if not math.isfinite(float(v)):raise Invalid("nonfinite_number")
        elif k=="ref":
            self.take();r=qref(v,self.sheet)
            if self.peek()[1]==":":
                self.take();k,b=self.take()
                if k!="ref":raise Invalid("unsupported_range")
                z=qref(b,r[0])
                if z[0]!=r[0]:raise Invalid("cross_sheet_range")
                if z[1]<r[1] or z[2]<r[2]:raise Invalid("reversed_range")
                if (z[1]-r[1]+1)*(z[2]-r[2]+1)>MAX_RANGE:raise Invalid("range_limit")
                self.refs.update((r[0],c,y) for c in range(r[1],z[1]+1) for y in range(r[2],z[2]+1))
            else:self.refs.add(r)
            if len(self.refs)>MAX_RANGE:raise Invalid("formula_reference_limit")
        elif k=="name":
            self.take()
            if v.upper() not in {"SUM","AVERAGE","MIN","MAX","COUNT","ABS"}:raise Invalid("unsupported_function")
            self.take("(");self.expr(level+1)
            while self.peek()[1]==",":self.take();self.expr(level+1)
            self.take(")")
        else:raise Invalid("unsupported_expression")
        while self.peek()[1] in {"+","-","*","/","^"}:
            op=self.peek()[1];prec={"+":1,"-":1,"*":2,"/":2,"^":3}[op]
            if prec<minp:break
            self.take();self.expr(level+1,prec+(op!="^"))
    def parse(self):
        self.expr()
        if self.peek()[0]:raise Invalid("unsupported_expression")
        return self.refs
def audit(data):
    if not isinstance(data,dict) or set(data)!={"sheets"} or not isinstance(data["sheets"],dict) or not data["sheets"]:raise Invalid("invalid_input")
    cells={};sheetnames=set()
    for sn,m in data["sheets"].items():
        if not re.fullmatch(SHEET,sn) or sn.lower() in sheetnames or not isinstance(m,dict):raise Invalid("invalid_sheet")
        sheetnames.add(sn.lower())
        for name,entry in m.items():
            if "$" in name:raise Invalid("invalid_cell")
            key=(sn.lower(),*parse_addr(name))
            if key in cells:raise Invalid("duplicate_cell")
            if len(cells)>=MAX_CELLS:raise Invalid("cell_limit")
            if not isinstance(entry,dict) or set(entry) not in ({"value"},{"formula"}):raise Invalid("invalid_cell_entry")
            val=next(iter(entry.values()))
            if "formula" in entry:
                if not isinstance(val,str):raise Invalid("invalid_formula")
            elif type(val) not in (str,int,float,bool,type(None)) or (isinstance(val,float) and not math.isfinite(val)):raise Invalid("invalid_value")
            cells[key]=entry
    graph={};issues=[];edges=0
    for key,entry in sorted(cells.items()):
        if "formula" not in entry:continue
        try: refs=Parser(entry["formula"],key[0]).parse()
        except Invalid as e:
            issues.append({"cell":display(key),"code":str(e)});continue
        edges+=len(refs)
        if edges>MAX_EDGES:raise Invalid("edge_limit")
        graph[key]=set(refs)
        for ref in sorted(refs):
            if ref not in cells:issues.append({"cell":display(key),"code":"missing_cell","reference":display(ref)})
    # SCCs via bounded reachability (<=256 formulas); no recursive graph traversal.
    def reachable(a):
        seen=set();stack=[a]
        while stack:
            x=stack.pop()
            for y in graph.get(x,()):
                if y in graph and y not in seen:seen.add(y);stack.append(y)
        return seen
    reach={a:reachable(a) for a in graph};handled=set();cycles=[]
    for a in sorted(graph):
        if a in handled or a not in reach[a]:continue
        group=sorted(b for b in reach[a] if a in reach[b])
        handled.update(group);cycles.append([display(b) for b in group])
    for group in cycles:
        for a in group:issues.append({"cell":a,"code":"cycle","component":group})
    return {"verdict":"review" if issues else "clear","cells":len(cells),"formulas":sum("formula" in v for v in cells.values()),"parsed_formulas":len(graph),"edges":edges,"dependencies":{display(k):[display(r) for r in sorted(v)] for k,v in sorted(graph.items())},"issues":issues,"cycles":cycles,"limitations":"Static restricted syntax; missing means absent explicit cell; no formula evaluation or workbook semantics."}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise Invalid("duplicate_json_key")
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise Invalid("input_limit")
        data=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(Invalid("nonfinite_number")))
        print(json.dumps(audit(data),sort_keys=True,allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError,OverflowError) as e:
        print(json.dumps({"error":str(e) if isinstance(e,Invalid) else "invalid_input"}));return 2
if __name__=="__main__":sys.exit(main())
