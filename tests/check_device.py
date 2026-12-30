"""Offline Chromium replay of the shared calculation engine and Atlas editor.

Uses existing Playwright and Chromium. No installation, outbound fetch or server.
"""
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from orbit.catalog import Catalog
from orbit.flow import Runner
from orbit.pilot import atlas


def run():
    assert __debug__, "Use non-optimized Python for verification."
    from playwright.sync_api import sync_playwright
    start = time.monotonic()
    catalog = Catalog()
    runner = Runner(catalog)
    html = atlas(catalog)
    browser_binary = shutil.which("chromium") or shutil.which("chromium-browser")
    assert browser_binary, "This verification uses a pre-existing Chromium."
    requests, errors, files, proofs = [], [], {}, {}
    roundoff = []
    def compare(actual,expected,numeric=False):
        if type(actual) is dict:
            assert type(expected) is dict and actual.keys()==expected.keys()
            for name in actual:
                compare(actual[name],expected[name],numeric)
        elif type(actual) is list:
            assert type(expected) is list and len(actual)==len(expected)
            for x,y in zip(actual,expected):
                compare(x,y,numeric)
        elif numeric and type(actual) in (float,int) and type(expected) in (float,int) and (
                type(actual) is float or type(expected) is float):
            # V8 versions may use different implementations of exp, log and pow.
            assert math.isclose(actual,expected,rel_tol=1e-11,abs_tol=1e-12),(actual,expected)
            if actual!=expected:
                roundoff.append(abs(actual-expected)/max(1,abs(actual),abs(expected)))
        else:
            assert type(actual)==type(expected) and actual==expected,(actual,expected)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=browser_binary, headless=True,
                                     args=["--disable-background-networking"])
        page = browser.new_page(viewport={"width":390,"height":844}, offline=True,
                                accept_downloads=True)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.resource_type)
                if r.url.startswith(("http:", "https:", "file:")) else None)
        page.set_default_timeout(5000)
        page.set_content(html)
        def download(button, filename):
            with page.expect_download() as event:
                page.click("#"+button)
            dl = event.value
            assert dl.suggested_filename == filename
            raw = dl.path().read_bytes()
            files[filename] = hashlib.sha256(raw).hexdigest()
            return raw

        def replay(key):
            flow = json.loads(download("labWorkflow","pocket-workflow.json"))
            result = json.loads(download("labResult","pocket-results.json"))
            assert result["status"]=="EXECUTED"
            planned = runner.plan(flow)
            actual = runner.run(flow,planned["plan_sha256"],key)
            assert actual["status"]=="EXECUTED"
            compare(actual["result"],result["result"],key in {
                "calibration_curve","calibration_unknown","nonlinear_response"})
            assert len(actual["steps"])==len(result["steps"])
            proofs[key]={"steps":len(result["steps"]),
                "checks":sum(x["checks"] for x in result["steps"]),"output_sha256":actual["result_sha256"]}
            return result["result"]

        def fits():
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),page.viewport_size

        page.click("#device")
        page.click("#logRun")
        fits()
        result = replay("process_review")
        assert result["time"]["wait_seconds"]==15 and result["queue"]["peak"]==3
        assert result["repair"]["total_cost"]==2 and result["first"]["conforming"]==1
        page.select_option("#logCase","1")
        assert page.locator("#labOutput .insert").count()==1
        html_report = download("labReport","pocket-report.html").decode()
        assert "suggested" in html_report and "<select" not in html_report and "<script" not in html_report
        for width in (320,390,1280):
            page.set_viewport_size({"width":width,"height":844})
            fits()
        page.set_viewport_size({"width":390,"height":844})
        page.select_option("#logMode","model")
        page.fill("#logExpected",'{"initial":"a","accepting":["b"],"transitions":[["a","Open","a"],["a","Close","b"]]}')
        page.click("#logRun")
        assert json.loads(page.locator("#labJson").text_content())["result"]["repair"]["total_cost"]==3
        page.fill("#logExpected",'{"test":true,"test":false}')
        page.click("#logRun")
        assert "Duplicate" in page.inner_text("#labNotice") and not page.is_visible("#labDownloads")
        page.select_option("#logMode","observe")
        page.fill("#logText",'case,task,start,end\n"unclosed')
        page.click("#logMap")
        assert page.is_disabled("#logRun")
        csv = ('end,task,case,start\n2025-02-03T14:00:12Z,<img src=x>,Å01,2025-02-03T09:00:00-05:00\n'
               '2025-02-03T14:00:20Z,"Test, again",Å01,2025-02-03T14:00:14Z\n')
        page.set_input_files("#logFile",{"name":"private-example.csv","mimeType":"text/csv","buffer":csv.encode()})
        page.wait_for_function("!document.getElementById('logRun').disabled")
        page.select_option("#logClock","iso8601")
        page.click("#logRun")
        result = replay("process_observe")
        assert result["time"]["wait_seconds"]==2 and result["time"]["active_seconds"]==18
        assert page.locator("#labOutput img").count()==0
        report = download("labReport","pocket-report.html").decode()
        assert "&lt;img src=x&gt;" in report and "<img" not in report and "private-example" not in report
        assert "private-example" not in download("labWorkflow","pocket-workflow.json").decode()
        page.select_option("#map-case","start")
        page.click("#logRun")
        assert not page.is_visible("#labDownloads") and not page.inner_text("#labOutput")
        page.click("#logSample")
        page.click("#logRun")
        assert page.is_visible("#labDownloads")
        page.click('[data-lab="science"]')
        page.click("#sciRun")
        fits()
        curve=replay("calibration_curve")
        assert curve["audit"]["stationary"] and curve["replicates"]["status"]=="ESTIMATED"
        assert len(curve["band"]["rows"])==121
        page.click("#sciInverse summary")
        page.fill("#sciReadings","4,7")
        page.click("#sciRecover")
        assert len(replay("calibration_unknown")["inverse"]["readings"])==2
        references=json.loads((ROOT/"orbit/reference/nist-measurements.json").read_text())
        compared=0
        for ref in references:
            page.select_option("#sciRef",ref["id"])
            page.click("#sciLoad")
            for i in range(len(ref.get("starts",[0]))):
                if i:
                    page.click("#sciAlt")
                page.click("#sciRun")
                assert page.is_visible("#labDownloads"),(ref["id"],page.inner_text("#labNotice"))
                review=json.loads(page.text_content("#labJson"))["result"]
                actual=review["fit"].get("parameters") or review["fit"]["coefficients"]
                certified=ref["certified"]["parameters"]
                assert len(actual)==len(certified)
                assert max(abs(a/b-1) for a,b in zip(actual,certified))<1e-6,ref["id"]
                assert page.locator("#labOutput svg").count()==2
                assert review["audit"]["stationary"] is True
                compared+=1
                fits()
        assert compared==30
        page.select_option("#sciRef","Gauss3")
        page.click("#sciLoad")
        page.click("#sciRun")
        nonlinear=replay("nonlinear_response")
        assert nonlinear["fit"]["converged"] and nonlinear["fit"]["df"]==242
        assert "certified" not in download("labWorkflow","pocket-workflow.json").decode()
        page.locator("#sciLevel").press("End")
        assert "At 250" in page.inner_text("#labOutput")
        report=download("labReport","pocket-report.html").decode()
        assert "At 250" in report and "<input" not in report and "<script" not in report
        for width in (320,390,1280):
            page.set_viewport_size({"width":width,"height":844})
            fits()
        page.set_viewport_size({"width":390,"height":844})
        page.fill("#sciInitial","1,2")
        page.click("#sciRun")
        assert not page.is_visible("#labDownloads")
        page.set_input_files("#sciFile",{"name":"private-batch.csv","mimeType":"text/csv",
            "buffer":b"weight,reading,level\n10,1,0\n1,4,1\n1,8,2\n1,9,3\n"})
        page.wait_for_function("!document.getElementById('sciRun').disabled")
        page.select_option("#sciFamily","polynomial")
        page.fill("#sciDegree","1")
        page.click("#sciRun")
        flow=download("labWorkflow","pocket-workflow.json").decode()
        assert "private-batch" not in flow and "NIST" not in page.inner_text("#labOutput")
        assert json.loads(flow)["inputs"]["weights"]==[10,1,1,1]
        page.fill("#sciText","x,y\n0,0\n1,2\n2,NaN\n")
        page.click("#sciMap")
        page.click("#sciRun")
        assert not page.is_visible("#labDownloads")
        page.click('[data-lab="tools"]')
        page.select_option("#labTool","process.variants")
        page.fill("#toolData",'{"unfinished":5}')
        page.select_option("#labTool","process.align")
        page.select_option("#labTool","process.variants")
        assert page.input_value("#toolData")=='{"unfinished":5}'
        page.click("#toolRun")
        assert not page.is_visible("#labDownloads")
        page.click("#toolSample")
        names=sorted(catalog.lab_routes)
        assert sorted(page.locator("#labTool option").all_text_contents())==names
        for name in names:
            page.select_option("#labTool",name)
            page.click("#toolRun")
            assert page.is_visible("#labDownloads"),(name,page.inner_text("#labNotice"))
            device=json.loads(page.text_content("#labJson"))
            compare(device["result"],catalog.execute(name,catalog.examples[name]),
                    name.startswith(("instrument.","response.")))
            fits()
        assert not errors and not requests,(errors,requests)
        version=browser.version
        browser.close()
    return dict(chromium=version,css_widths=[320,390,1280],physical_phone=False,
                on_device_equal_to_local=len(names),workflow_proofs=proofs,nist_fits_checked=compared,
                float_comparison=dict(relative_tolerance=1e-11,absolute_tolerance=1e-12,
                    nonidentical_floats=len(roundoff),max_difference_over_max_one_or_magnitude=max(roundoff,default=0),
                    exact_integer_counts_and_flags=True),
                verified_downloads=sorted(files),invalid_inputs_clear_previous_output=True,
                html_escaped=True,scriptless_report=True,filename_omitted=True,
                network_requests=len(requests),page_errors=len(errors),
                seconds=round(time.monotonic()-start,3))


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
