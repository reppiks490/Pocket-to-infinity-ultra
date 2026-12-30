"""Compose reviewed local inventories. Catalog text can never select a launcher."""
from collections import Counter
import hashlib
from copy import deepcopy
from pathlib import Path

import offline_cli
from ultra.common import bounded_file, digest, encode, parse, require, Refusal
from ultra.combined import Combined
from ultra.portable import W08
from . import decision, evidence

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "orbit/native_examples.json": "865151bf028c6692789f3e1cd2fcccd7088e878e14909ced9d120e5187d3f264",
    "orbit/node_examples.json": "21e16d49226157517864931f1f48f51fb4fbc06a3c2436206c89683aaf4f15f3",
    "portable_unified/source_pins.json": "1bb3d33e88573903175ce865ba29b650be9ccf346770b303f543d22eddfad26d",
    "portable_unified/unified.py": "bee84fb70dfaf82e751da8e8a6f731171f3976acbff55fa47673a1b5fd9049d6",
    "orbit/extra.json": "4475c90bc53bf56704d731f0a55235b9b6904f3999150cee2f72319f2a1ad277",
}
MANIFEST = "398d859f34c3d641f440f8490ae3564389af724ab1c9244bf41efc72ce7a32c2"
TYPES = {"array": list, "integer": int, "number": (int, float), "object": dict,
         "string": str, "boolean": bool, "null": type(None)}


def valid(t, v):
    if type(t) is list:
        return any(valid(kind,v) for kind in t)
    if t in ("any",None):
        return True
    return t in TYPES and isinstance(v, TYPES[t]) and not (type(v) is bool and t != "boolean")


def stamp():
    paths = list(ROOT.glob("orbit/*.py")) + list(ROOT.glob("ultra/*.py"))
    paths += [ROOT/"pocket.py", ROOT/"offline_cli.py"] + [ROOT/n for n in PINS]
    hashes = {p.relative_to(ROOT).as_posix():hashlib.sha256(bounded_file(p, 2_000_000)).hexdigest()
              for p in sorted(paths)}
    require(all(hashes[k] == v for k,v in PINS.items()), "source mismatch")
    for rel,expected in parse(bounded_file(ROOT/"portable_unified/source_pins.json",500000)).items():
        p=ROOT/rel
        require(p.resolve()==p and hashlib.sha256(bounded_file(p,2_000_000)).hexdigest()==expected,
                "pinned worker changed")
    return digest(hashes)


def shape(fields):
    return dict(type="object", properties={k:{"type":v} for k,v in fields.items()},
                required=list(fields), additionalProperties=False)


def validate(schema, obj):
    """Transport-level admission. Individual workers enforce domain restrictions."""
    require(valid(schema.get("type"),obj), "field type mismatch")
    if "enum" in schema:
        require(any(type(obj) is type(v) and obj==v for v in schema["enum"]), "value outside enum")
    if type(obj) is dict:
        props = schema.get("properties",{})
        require(set(schema.get("required",())) <= obj.keys(), "required field missing")
        require(schema.get("additionalProperties") is not False or obj.keys() <= props.keys(),
                "unexpected field")
        for k,v in obj.items():
            if k in props:
                validate(props[k],v)
    if type(obj) is list:
        require(schema.get("minItems",0)<=len(obj)<=schema.get("maxItems",100000),"array length")
        if "items" in schema and type(schema["items"]) is dict:
            for v in obj:
                validate(schema["items"],v)
    if type(obj) is str:
        require(schema.get("minLength",0)<=len(obj)<=schema.get("maxLength",524288),"string length")
    if type(obj) in (float,int):
        require(("minimum" not in schema or obj>=schema["minimum"]) and
                ("maximum" not in schema or obj<=schema["maximum"]), "number outside bounds")


class Catalog:
    def __init__(self, portable=None):
        self.revision = stamp()
        from portable_unified import unified
        self.gateway = unified
        self.names, native = unified.load()
        self.pack = {**decision.ROUTES, **evidence.ROUTES}
        self.entries, self.schemas, self.examples = {}, {}, {}
        self.runtime = Combined(portable)
        self.overlap = []
        manifest = offline_cli.manifest()
        require(manifest["digest"]==MANIFEST,"offline component version")
        extra = parse(bounded_file(ROOT/"orbit/extra.json",100000))
        node = bool(offline_cli.node_runtime())
        titles = {r["id"]:r["title"] for r in manifest["tools"]}
        require(set(titles)-self.names.keys()==extra.keys(), "catalog mismatch")
        for r in native:
            name = r["name"]
            group = self.names[name]
            needs_node = unified.GROUPS[group][0].endswith(".mjs")
            if name in titles:
                self.overlap.append(name)
            self.add(name, titles.get(name,r["description"]), "offline" if name in titles else group,
                     r["inputSchema"], available=(node or not needs_node))
        for key, types in {
            "table.parse_delimited":{"table":"object","row_count":"integer","types":"array"},
            "table.group_summary":{"groups":"array","measure":"string","group_by":"array"},
            "table.profile":{"columns":"array","rows":"integer"},
            "html.report_create":{"html":"string","sha256":"string","section_count":"integer","bytes":"integer",
                                 "table_body_row_count":"integer","scope":"string"},
            "measure.convert":{"converted":"object","places":"integer","from_unit":"string","to_unit":"string",
                               "dimension":"string","rounding":"string"},
            "ultra.validation.point":{"errors":"array","mae":"number","bias":"number","rmse":"number","wape":"any"}
        }.items():
            self.entries[key]["outputs"]=types
        for name, schema in extra.items():
            self.add(name,titles[name],"offline",schema,available=node)
        for name, d in self.runtime.catalog.items():
            if name in titles:
                continue
            if d["kind"]=="public_read":
                continue
            if name in self.names:
                self.overlap.append(name)
                continue
            engine = "portable" if portable and name in portable.routes else "research"
            self.add(name,d["description"],engine,d["input_schema"] or {"type":"object","x-runtime-check":True},
                     {k:"any" for k in d.get("outputs",[])},d.get("example_arguments"))
        for name,d in self.pack.items():
            self.add(name,d["description"],name.split(".")[0],shape(d["inputs"]),
                     d["outputs"],d["example"])
        self.samples={}
        for file in ("native_examples.json","node_examples.json"):
            data=parse(bounded_file(ROOT/"orbit"/file,1_000_000),1_000_000)
            for name,row in data.items():
                require(name in self.entries and name not in self.examples,"invalid example binding")
                self.examples[name]=row["args"]
                # One witnessed result is a useful wiring hint, never a universal contract.
                self.samples[name]=row["output_keys"]
        self.external = 293 if portable else 0
        self.version = digest([self.revision,MANIFEST,W08 if portable else None,self.entries,self.schemas])

    def add(self,name,description,engine,schema,outputs=None,example=None,available=True):
        require(name not in self.entries,"route collision")
        self.entries[name]=dict(route=name,description=description,engine=engine,
            inputs={k:s.get("type","any") for k,s in schema.get("properties",{}).items()},
            required=schema.get("required",[]),outputs=outputs or {},available=available)
        self.schemas[name]=schema
        if example is not None:
            self.examples[name]=example

    def describe(self,name):
        require(type(name) is str and name in self.entries, "unknown or nonlocal route")
        entry = self.entries[name]
        out = dict(entry, input_schema=self.schemas[name],permission="local_compute")
        if name in self.examples:
            out["example"]=self.examples[name]
        if name in self.samples:
            out["sample_output_fields"]=self.samples[name]
        if entry["engine"]=="offline" and entry["available"]:
            d = self.runtime.discover(route=name)
            out.update(example=d["example_arguments"],output_schema=d["output_schema"])
        return deepcopy(out)

    def counts(self):
        return dict(ids=len(self.entries), by_engine=dict(Counter(d["engine"] for d in self.entries.values())),
                    workflows=1, overlap_ids_removed=len(self.overlap), excluded_public=self.external,
                    node_on_path=bool(offline_cli.node_runtime()), verified_live_registry=False,
                    inventory_sha256=self.version,
                    note="Registered IDs include one study. Availability indicates launcher presence only. Dependencies and valid inputs are checked at execution.")

    def execute(self,name,args):
        require(name in self.entries and self.entries[name]["available"], "local route unavailable")
        validate(self.schemas[name],args)
        engine=self.entries[name]["engine"]
        if name in self.pack:
            d=self.pack[name]
            out=d["run"](args)
            require(type(out) is dict and out.keys()==d["outputs"].keys() and
                    all(valid(t,out[k]) for k,t in d["outputs"].items()),"pack output contract failed")
        elif engine in ("research","portable","offline"):
            if engine=="portable":
                ready=self.runtime.call(name,args,"plan")
                require(ready["status"]=="READY_TO_TEST","portable validation failed")
            r=self.runtime.call(name,args,"execute")
            if engine=="portable":
                require(ready["input_sha256"]==r["input_sha256"],"portable input changed")
            require(r.get("status")=="EXECUTED" and r.get("route")==name and
                    digest(r["result"])==r.get("result_sha256"), "receipt mismatch")
            out=r["result"]
        else:
            out=self.gateway.invoke(self.names,name,args)
        require(type(out) is dict and len(encode(out))<=4_000_000,"invalid or oversized result")
        return out
