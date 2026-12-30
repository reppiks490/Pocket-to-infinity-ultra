"""Compose reviewed local inventories. Catalog text can never select a launcher."""
from collections import Counter
import hashlib
from copy import deepcopy
from pathlib import Path
from importlib.util import find_spec
import subprocess
import sys

import offline_cli
from ultra.common import bounded_file, digest, encode, parse, require, Refusal
from ultra.combined import Combined
from ultra.portable import W08
from . import decision, evidence, labs, lab_pins

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    **lab_pins.PINS,
    "orbit/native_examples.json": "4dcf07f26235349a37315a8ba162f1e4fbd6957c570a11553c9f6c15f22d9bee",
    "orbit/node_examples.json": "21e16d49226157517864931f1f48f51fb4fbc06a3c2436206c89683aaf4f15f3",
    "orbit/atlas.html": "bc4071b03e1fce792f1c96105a73598b9d59bb1e92a36aac558d295a4551c363",
    "portable_unified/source_pins.json": "bfd711c504554f415e532b1e9ca78df0251ab6c5bcc0decdbe0810ec37b48926",
    "portable_unified/unified.py": "fb0f763b5635800716eda7166536c96ede0cd725fb83daafee4bf8223ab18371",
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


def image_runtime_available():
    """Probe the exact isolated Python mode used by the native worker."""
    try:
        if find_spec("PIL") is not None:
            return True
    except (ImportError, ValueError):
        pass
    try:
        checked=subprocess.run([sys.executable,"-I","-B","-c","import PIL"],
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            timeout=5,check=False)
        return checked.returncode==0
    except (OSError, subprocess.SubprocessError):
        return False


def stamp():
    paths = list(ROOT.glob("orbit/*.py")) + list(ROOT.glob("ultra/*.py"))
    paths += [ROOT/"pocket.py", ROOT/"offline_cli.py"] + [ROOT/n for n in PINS]
    hashes = {p.relative_to(ROOT).as_posix():hashlib.sha256(bounded_file(p, 2_000_000)).hexdigest()
              for p in sorted(paths)}
    require(all((ROOT/k).resolve()==ROOT/k and hashes[k] == v for k,v in PINS.items()), "source mismatch")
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
        image = image_runtime_available()
        titles = {r["id"]:r["title"] for r in manifest["tools"]}
        require(set(titles)-self.names.keys()==extra.keys(), "catalog mismatch")
        for r in native:
            name = r["name"]
            group = self.names[name]
            needs_node = unified.GROUPS[group][0].endswith(".mjs")
            needs_image = group == "image"
            if name in titles:
                self.overlap.append(name)
            self.add(name, titles.get(name,r["description"]), "offline" if name in titles else group,
                     r["inputSchema"], available=(node or not needs_node) and (image or not needs_image))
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
        image_outputs = {
            "width":"integer", "height":"integer", "mode":"string", "png_base64":"string",
            "png_sha256":"string", "rgba_sha256":"string", "bytes":"integer",
            "input_sha256":"array", "engine":"string", "scope":"string",
        }
        for name in ("image.png_crop", "image.png_resize_nearest", "image.png_pad",
                     "image.png_alpha_composite"):
            self.entries[name]["outputs"] = dict(image_outputs)
        self.entries["image.png_resize_nearest"]["outputs"]["resampling"] = "string"
        self.entries["image.png_alpha_composite"]["outputs"]["operation"] = "string"
        self.entries["image.png_contact_sheet"]["outputs"] = {
            **image_outputs, "placements":"array", "rows":"integer", "columns":"integer"
        }
        self.entries["image.png_palette_histogram"]["outputs"] = {
            "width":"integer", "height":"integer", "pixels":"integer",
            "distinct_colors":"integer", "colors":"array", "other_pixels":"integer",
            "input_sha256":"string", "scope":"string"
        }
        table_result={"table":"object","row_count":"integer"}
        for name in ("table.filter_conditions","table.sort_stable"):
            self.entries[name]["outputs"]={**table_result,"source_indices":"array"}
        self.entries["table.derive_numeric"]["outputs"]={
            **table_result,"missing_inputs":"integer","zero_denominators":"integer"
        }
        for name in ("table.group_running_sum","table.group_rolling_summary"):
            self.entries[name]["outputs"]={**table_result,"group_count":"integer"}
        self.entries["table.key_quality"]["outputs"]={
            "rows":"integer","distinct_complete_keys":"integer","missing_key_indices":"array",
            "duplicate_groups":"array","missing_required":"array","missing_counts":"object",
            "valid":"boolean"
        }
        output_contracts={
            "text.reading_estimate":{"word_count":"integer","words_per_minute":"integer","seconds_exact":"object","seconds_rounded_up":"integer","estimate_only":"boolean"},
            "text.ari_readability":{"characters_alnum":"integer","words":"integer","sentence_like_chunks":"integer","ari_exact":"object","ari_estimate":"number","heuristic_only":"boolean"},
            "text.unicode_inventory":{"codepoint_count":"integer","unique_codepoints":"integer","unicode_data_version":"string","items":"array","normalization_applied":"boolean"},
            "math.integer_base_convert":{"from_base":"integer","to_base":"integer","converted":"string","decimal":"string"},
            "math.integer_to_english":{"integer":"integer","words":"string","convention":"string"},
            "math.combinatorics_counts":{"n":"integer","k":"integer","combinations_exact":"string","permutations_exact":"string","factorial_n_exact":"string"},
            "text.literal_case_format":{"style":"string","formatted":"string","word_count":"integer","literal_only":"boolean"},
            "diagram.degree_summary":{"node_count":"integer","edge_count":"integer","degrees":"array","isolates":"array","degree_sum":"integer"},
            "diagram.components":{"component_count":"integer","components":"array","connected":"boolean"},
            "diagram.forest_summary":{"node_count":"integer","edge_count":"integer","component_count":"integer","components":"array","cycle_rank":"integer","is_forest":"boolean","is_tree":"boolean"},
            "diagram.adjacency_matrix":{"nodes":"array","matrix":"array","edge_count":"integer"},
            "diagram.from_adjacency":{"diagram":"object","edge_count":"integer"},
            "diagram.compare_structure":{"added_nodes":"array","removed_nodes":"array","added_edges":"array","removed_edges":"array","unchanged_nodes":"integer","unchanged_edges":"integer","unchanged":"boolean"}
        }
        for name,fields in output_contracts.items():
            self.entries[name]["outputs"]=fields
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
        self.lab_routes=set()
        for d in labs.descriptors():
            name=d["name"]
            self.add(name,d["description"],name.split(".")[0],d["input_schema"],
                     d["outputs"],d["example"],available=node)
            self.lab_routes.add(name)
            self.entries[name]["on_device"]=True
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
        from .recipes import RECIPES
        return dict(ids=len(self.entries), by_engine=dict(Counter(d["engine"] for d in self.entries.values())),
                    on_device=len(self.lab_routes),
                    workflows=len(RECIPES), overlap_ids_removed=len(self.overlap), excluded_public=self.external,
                    node_on_path=bool(offline_cli.node_runtime()), verified_live_registry=False,
                    inventory_sha256=self.version,
                    note="Registered IDs include one study. Availability indicates launcher presence only. Dependencies and valid inputs are checked at execution.")

    def execute(self,name,args):
        require(name in self.entries and self.entries[name]["available"], "local route unavailable")
        validate(self.schemas[name],args)
        engine=self.entries[name]["engine"]
        if name in self.lab_routes:
            out=labs.invoke(name,args)
            outputs=self.entries[name]["outputs"]
            require(type(out) is dict and out.keys()==outputs.keys() and
                    all(valid(t,out[k]) for k,t in outputs.items()),"lab output contract failed")
        elif name in self.pack:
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
