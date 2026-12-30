"""Check the offline report totals, tamper detection and small-screen controls."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.orbit_benchmark_report import load,report,audit,ARMS
from ultra.common import require


def run():
    from playwright.sync_api import sync_playwright
    cases,runs=load()
    html=report(cases,runs)
    detected=0
    def change_selection(r):
        r["cases"][0]["selected"]="wrong"
    def change_score(r):
        r["summary"]["assisted"]["correct"]+=1
    def change_value(r):
        r["cases"][0]["projection"]["value"]="11"
    def change_words(r):
        r["cases"][0]["model"]["text"]="777777777"
    def change_question(r):
        r["cases"][0]["request_sha256"]="0"*64
    def change_cost(r):
        r["summary"]["projection"]["provider_fees_usd"]=1
    def change_time(r):
        r["cases"][0]["model"]["ms"]+=10
    for fn in [change_selection,change_score,change_value,change_words,change_question,change_cost,change_time]:
        trial=copy.deepcopy(runs[-1])
        fn(trial)
        try:
            audit(trial,cases,runs[-1]["fixture_sha256"],runs[-1]["max_tokens"])
        except ValueError:
            detected+=1
        else:
            raise ValueError("A changed trial escaped its consistency checks.")
    binary=shutil.which("chromium") or shutil.which("chromium-browser")
    require(binary,"Existing Chromium required.")
    sizes=[(320,640),(390,844),(1280,800)]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=binary,args=["--disable-background-networking"])
        requests,errors=[],[]
        page=browser.new_page(offline=True)
        page.on("request",lambda r: requests.append(r.resource_type))
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_content(html)
        details=page.locator("details:visible")
        comparisons=0
        for width,height in sizes:
            page.set_viewport_size(dict(width=width,height=height))
            for i,r in enumerate(runs):
                page.select_option("#trial",str(i))
                require(details.count()==60)
                scores=page.locator("section:visible .score").all_text_contents()
                require(scores==[str(r["summary"][k]["correct"])+" / 60" for k in ARMS])
                page.select_option("#family","regret")
                require(details.count()==6)
                page.locator("details:visible summary").first.click()
                require(str(cases[6]["expected"]) in details.first.text_content())
                require(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                page.locator("details:visible summary").first.click()
                page.select_option("#family","")
                page.fill("#term","regret-3")
                require(details.count()==1)
                page.fill("#term","")
                for key,expected in [("missed",60-r["summary"]["projection"]["correct"]),
                                     ("gained",r["paired"]["improved"]),("regressed",r["paired"]["regressed"])]:
                    page.select_option("#outcome",key)
                    require(details.count()==expected)
                    comparisons+=1
                page.select_option("#outcome","")
        require(not errors and not requests)
        version=browser.version
        browser.close()
    return dict(chromium=version,viewports=sizes,filter_checks=comparisons,trial_rows=len(cases)*len(runs),
        negative_controls=detected,requests=len(requests),page_errors=len(errors),
        report_sha256=hashlib.sha256((html+"\n").encode()).hexdigest())


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
