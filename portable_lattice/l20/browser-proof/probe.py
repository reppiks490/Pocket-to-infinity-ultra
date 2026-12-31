"""Pinned artifact static verification and specified executable-only launch probe."""
import hashlib,importlib.metadata,json,os,re,subprocess,sys
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
class Parser(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.tags=[];self.attrs=[];self.text=[]
    def handle_starttag(self,tag,attrs):self.tags.append(tag);self.attrs.extend(attrs)
    def handle_data(self,data):self.text.append(data)
def static():
    pins=json.loads((ROOT/"INPUT_PINS.json").read_text())
    for group in pins:
        for name,digest in group["members"].items():
            if sha((ROOT/"inputs"/name).read_bytes())!=digest:raise ValueError("member pin mismatch")
    out={}
    for label,folder in [("L03-C","l03/js-coverage"),("L09-C","l09/js-capacity"),("L10-C","l10/js-bounds")]:
        d=ROOT/"inputs"/"portable_lattice"/folder
        res=subprocess.run(["node",str(d/"cli.mjs")],input=(d/"example.json").read_bytes(),capture_output=True,timeout=15)
        expected=(d/"example.expected.json").read_bytes()
        out[label]={"exit":res.returncode,"expected_sha256":sha(expected),"actual_sha256":sha(res.stdout),
                    "exact_node_bytes":res.returncode==0 and res.stdout==expected,
                    "semantic_json_match":res.returncode==0 and json.loads(res.stdout)==json.loads(expected)}
    raw=(ROOT/"inputs/portable_lattice/l19/comparative/example.html").read_bytes()
    text=raw.decode("utf-8");p=Parser();p.feed(text)
    svgs=[ElementTree.fromstring(x) for x in re.findall(r"<svg\b.*?</svg>",text,re.S)]
    ns="{http://www.w3.org/2000/svg}"
    return {"node_version":subprocess.check_output(["node","--version"],text=True).strip(),"node_fixtures":out,
            "static_html":{"sha256":sha(raw),"table_count":p.tags.count("table"),"caption_count":p.tags.count("caption"),
                           "column_headers":p.attrs.count(("scope","col")),"row_headers":p.attrs.count(("scope","row")),
                           "svg_count":len(svgs),"svg_titles_and_labels":all(n.attrib.get("role")=="img" and n.findall(ns+"title") and n.findall(ns+"text") for n in svgs),
                           "no_active_markup":not any(x in p.tags for x in ("script","iframe","img","input")) and not any(k.startswith("on") or k in ("src","href") for k,_ in p.attrs),
                           "grid_and_capacity_text":all(w in " ".join(p.text) for w in ("UTC grid observations","Declared duration and capacity","2 / 3"))},
            "note":"Static parser and actual Node fixtures only; not Chromium or viewport evidence."}
def attempt_chromium():
    version=subprocess.run(["/usr/bin/chromium","--version"],capture_output=True,text=True,timeout=5)
    result={"specified_executable":"/usr/bin/chromium","wrapper_target_present":os.path.isfile("/usr/lib/chromium/chromium"),
            "version_exit":version.returncode,"version_stdout":version.stdout.strip(),"version_stderr":version.stderr.strip(),
            "playwright_version":importlib.metadata.version("playwright"),"headless":True,"chromium_sandbox":True}
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path="/usr/bin/chromium",headless=True,chromium_sandbox=True,timeout=5000)
            result.update(launch="succeeded_only",browser_version=browser.version)
            browser.close()
    except Exception as exc:
        msg=str(exc)
        result.update(launch="blocked",error_type=type(exc).__name__,
                      launch_error="EROFS read-only filesystem during temporary artifact directory creation" if "EROFS" in msg else "specified Chromium launch failed")
    result["module_browser_imports"]="not_run"
    result["browser_fixture_comparisons"]="not_run"
    result["viewport_checks"]="not_run"
    result["screenshots"]="not_run"
    return result
if __name__=="__main__":
    result={"static":static()}
    if sys.argv[1:]==["--attempt-chromium"]:result["chromium"]=attempt_chromium()
    elif sys.argv[1:]:raise SystemExit("Usage: probe.py [--attempt-chromium]")
    print(json.dumps(result,sort_keys=True,indent=2))

