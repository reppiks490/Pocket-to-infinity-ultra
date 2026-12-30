#!/usr/bin/env python3
"""Optional real-browser check for the offline Atlas image flow.

Needs an existing Playwright install and Chromium binary; it downloads neither.
Run with: python3 tests/verify_atlas_mobile.py
"""
import base64
import copy
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import sys
from threading import Thread
import time
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from orbit.catalog import Catalog
from orbit.flow import Runner
from orbit.pilot import atlas


def wait_for_text(page,selector,predicate,timeout=5):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        value=page.locator(selector).text_content() or ""
        if predicate(value):
            return value
        page.wait_for_timeout(50)
    raise AssertionError("Timed out waiting for %s: %r"%(selector,page.locator(selector).text_content()))


def main():
    started=time.monotonic()
    from playwright.sync_api import sync_playwright
    chromium=os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chromium:
        raise RuntimeError("An already installed Chromium executable is required; this check does not install one.")
    catalog=Catalog()
    example=catalog.examples["image.png_contact_sheet"]["images"]
    with tempfile.TemporaryDirectory(prefix="pocket-atlas-mobile-") as temp:
        pagefile=Path(temp)/"atlas.html"
        pagefile.write_text(atlas(catalog),encoding="utf-8")
        script_errors=[];external_requests=[]
        class QuietHandler(SimpleHTTPRequestHandler):
            def log_message(self,*_):pass
        server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=temp))
        Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path=chromium,headless=True,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=3,accept_downloads=True)
            page.on("pageerror",lambda error:script_errors.append(str(error)))
            page.on("request",lambda request:external_requests.append(request.url) if request.url.startswith(("https://","http://")) and "127.0.0.1" not in request.url and "localhost" not in request.url else None)
            page.goto("http://127.0.0.1:%d/atlas.html"%server.server_port,wait_until="load")
            totals=page.locator("#totals").inner_text()
            assert totals.startswith(str(len(catalog.entries))+" ROUTES"),totals
            assert page.locator("#imageStudio").is_visible()
            assert page.locator("#tableStudio").is_visible()
            assert page.locator("#utilityStudio").is_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= 390")
            page.locator("#quickContact").click()
            selected=[{"name":"private-source-name-%d.png"%i,"mimeType":"image/png",
                       "buffer":base64.b64decode(value,validate=True)} for i,value in enumerate(example)]
            page.locator('[data-png-field="images"]').set_input_files(selected)
            wait_for_text(page,"#status",lambda value:value=="Ready for Pocket to validate.")
            workflow=json.loads(page.locator("#json").text_content())
            assert [step["route"] for step in workflow["steps"]]==[
                "image.png_contact_sheet","image.png_palette_histogram"]
            assert workflow["steps"][0]["args"]["images"]==example
            assert "private-source-name" not in json.dumps(workflow)
            assert page.locator("#save").is_enabled()
            assert page.evaluate("document.documentElement.scrollWidth <= 390")
            runner=Runner(catalog);plan=runner.plan(workflow)
            result=runner.run(workflow,plan["plan_sha256"],"atlas-mobile")
            assert result["status"]=="EXECUTED"
            payload=json.dumps(result,separators=(",",":"))
            result_file={"name":"pocket-result.json","mimeType":"application/json","buffer":payload.encode()}
            page.locator("#resultFile").set_input_files(result_file)
            wait_for_text(page,"#resultStatus",lambda value:value.startswith("Loaded locally."))
            page.locator("#verifyResults").click()
            wait_for_text(page,"#resultStatus",lambda value:value.startswith("Verified 1 PNG artifact"))
            assert page.locator(".image-result img").count()==1
            assert "SHA-256 verified" in page.locator(".image-result").inner_text()
            with page.expect_download() as download:
                page.get_by_role("button",name="Download verified PNG").click()
            assert download.value.suggested_filename=="pocket-1.png"
            changed=copy.deepcopy(result)
            encoded=changed["result"]["s1"]["png_base64"]
            raw=bytearray(base64.b64decode(encoded,validate=True));raw[45]^=1
            changed["result"]["s1"]["png_base64"]=base64.b64encode(raw).decode("ascii")
            page.locator("#resultJson").fill(json.dumps(changed,separators=(",",":")))
            page.locator("#verifyResults").click()
            wait_for_text(page,"#resultStatus",lambda value:"SHA-256 does not match" in value)
            assert page.locator(".image-result img").count()==0
            page.locator("#browse").click()
            page.once("dialog",lambda dialog:dialog.accept())
            page.locator("#quickResize").click()
            resize_example=catalog.examples["image.png_resize_nearest"]["png_base64"]
            page.locator("#steps article").nth(0).locator('[data-png-field="png_base64"]').set_input_files({
                "name":"second-private-name.png","mimeType":"image/png",
                "buffer":base64.b64decode(resize_example,validate=True)})
            wait_for_text(page,"#status",lambda value:value=="Ready for Pocket to validate.")
            resize_flow=json.loads(page.locator("#json").text_content())
            assert [step["route"] for step in resize_flow["steps"]]==[
                "image.png_resize_nearest","image.png_palette_histogram"]
            resize_plan=runner.plan(resize_flow)
            resize_result=runner.run(resize_flow,resize_plan["plan_sha256"],"atlas-resize")
            assert resize_result["status"]=="EXECUTED"
            assert resize_result["result"]["s1"]["width"]==128
            assert resize_result["result"]["s1"]["height"]==128
            page.locator("#resultJson").fill(json.dumps(resize_result,separators=(",",":")))
            page.locator("#verifyResults").click()
            wait_for_text(page,"#resultStatus",lambda value:value.startswith("Verified 1 PNG artifact"))
            assert "128 × 128 px" in page.locator(".image-result").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth <= 390")
            page.locator("#browse").click()
            csv=("id,group,value,denom\r\n"
                 "1,A,4,2\r\n2,B,9,3\r\n3,A,,2\r\n4,A,6,0\r\n5,B,3,1\r\n6,A,4,2\r\n")
            page.locator("#tableFile").set_input_files({"name":"private-source.csv","mimeType":"text/csv","buffer":csv.encode()})
            wait_for_text(page,"#tableStatus",lambda value:value.startswith("Loaded 6 rows"))
            page.locator('[data-table-type="2"]').select_option("number")
            page.locator('[data-table-type="3"]').select_option("number")
            page.locator("#csvSort").select_option("group")
            page.locator("#csvLeft").select_option("value")
            page.locator("#csvRight").select_option("denom")
            page.locator("#csvGroup").select_option("group")
            page.once("dialog",lambda dialog:dialog.accept())
            page.locator("#buildTableFlow").click()
            wait_for_text(page,"#status",lambda value:value=="Ready for Pocket to validate.")
            table_flow=json.loads(page.locator("#json").text_content())
            assert [step["route"] for step in table_flow["steps"]]==[
                "table.filter_conditions","table.sort_stable","table.derive_numeric",
                "table.group_running_sum","table.group_rolling_summary","table.key_quality"]
            assert table_flow["steps"][0]["args"]["table"]["headers"]==["id","group","value","denom"]
            assert table_flow["steps"][0]["args"]["table"]["rows"][2]==["3","A",None,2]
            assert "private-source.csv" not in json.dumps(table_flow)
            table_plan=runner.plan(table_flow)
            table_result=runner.run(table_flow,table_plan["plan_sha256"],"atlas-table")
            assert table_result["status"]=="EXECUTED"
            assert table_result["result"]["s3"]["zero_denominators"]==1
            assert table_result["result"]["s4"]["table"]["rows"][3][-1]==4
            assert not table_result["result"]["s6"]["valid"]
            assert table_result["result"]["s6"]["missing_counts"]["value"]==1
            page.locator("#tableFile").set_input_files({"name":"broken.csv","mimeType":"text/csv","buffer":b'a,b\n1,"unterminated'})
            wait_for_text(page,"#tableStatus",lambda value:"unclosed quoted cell" in value)
            assert page.locator("#buildTableFlow").is_disabled()
            assert not page.locator("#tableControls").is_visible()
            bad_number="id,value,denom\n1,not-a-number,2\n"
            page.locator("#browse").click()
            page.locator("#tableFile").set_input_files({"name":"typed-check.csv","mimeType":"text/csv","buffer":bad_number.encode()})
            wait_for_text(page,"#tableStatus",lambda value:value.startswith("Loaded 1 rows"))
            page.locator('[data-table-type="1"]').select_option("number")
            page.locator('[data-table-type="2"]').select_option("number")
            page.once("dialog",lambda dialog:dialog.accept())
            page.locator("#buildTableFlow").click()
            wait_for_text(page,"#tableStatus",lambda value:"value must be a finite number" in value)
            forty=",".join("c%d"%i for i in range(40))+"\n"+",".join("v" for _ in range(40))+"\n"
            page.locator("#tableFile").set_input_files({"name":"forty.csv","mimeType":"text/csv","buffer":forty.encode()})
            wait_for_text(page,"#tableStatus",lambda value:"Loaded 1 rows × 40 columns" in value)
            assert page.locator("#buildTableFlow").is_disabled()
            forty_one=",".join("c%d"%i for i in range(41))+"\n"+",".join("v" for _ in range(41))+"\n"
            page.locator("#tableFile").set_input_files({"name":"forty-one.csv","mimeType":"text/csv","buffer":forty_one.encode()})
            wait_for_text(page,"#tableStatus",lambda value:"exceeds 40 columns" in value)
            assert not page.locator("#tableControls").is_visible()
            page.once("dialog",lambda dialog:dialog.accept())
            page.locator("#quickText").click()
            wait_for_text(page,"#status",lambda value:value=="Ready for Pocket to validate.")
            text_flow=json.loads(page.locator("#json").text_content())
            assert [step["route"] for step in text_flow["steps"]]==[
                "text.reading_estimate","text.ari_readability","text.unicode_inventory","text.literal_case_format"]
            text_result=runner.run(text_flow,runner.plan(text_flow)["plan_sha256"],"atlas-text")
            assert text_result["status"]=="EXECUTED"
            assert text_result["result"]["case"]["formatted"]=="pocket-atlas-tools"
            page.locator("#browse").click()
            page.once("dialog",lambda dialog:dialog.accept())
            page.locator("#quickDiagram").click()
            wait_for_text(page,"#status",lambda value:value=="Ready for Pocket to validate.")
            diagram_flow=json.loads(page.locator("#json").text_content())
            assert [step["route"] for step in diagram_flow["steps"]]==[
                "diagram.adjacency_matrix","diagram.from_adjacency","diagram.compare_structure",
                "diagram.degree_summary","diagram.components","diagram.forest_summary"]
            diagram_result=runner.run(diagram_flow,runner.plan(diagram_flow)["plan_sha256"],"atlas-diagram")
            assert diagram_result["status"]=="EXECUTED"
            assert diagram_result["result"]["compare"]["unchanged"]
            assert diagram_result["result"]["components"]["component_count"]==2
            assert diagram_result["result"]["forest"]["cycle_rank"]==1
            assert page.evaluate("document.documentElement.scrollWidth <= 390")
            assert not external_requests,external_requests
            assert not script_errors,script_errors
            browser.close()
        server.shutdown();server.server_close()
    return {"viewport_css_px":[390,844],"device_scale_factor":3,"image_routes":2,
            "image_files_selected":len(example)+1,"workflow_saved_enabled":True,
            "pocket_runs":2,"verified_png_download":"pocket-1.png",
            "tampered_hash_refused":True,"table_routes":6,"csv_rows":6,
            "table_pocket_runs":1,"zero_denominator_checked":True,
            "invalid_quoted_csv_refused":True,"invalid_numeric_refused":True,
            "40_column_boundary":"accepted","41_column_boundary":"refused",
            "text_quickstart_routes":4,"text_pocket_runs":1,
            "diagram_quickstart_routes":6,"diagram_pocket_runs":1,
            "diagram_matrix_roundtrip":True,
            "source_filename_excluded":True,
            "external_requests":0,"page_errors":0,
            "wall_seconds":round(time.monotonic()-started,3),
            "note":"Chromium headless at a mobile viewport; not a physical handset."}


if __name__=="__main__":
    print(json.dumps(main(),indent=2))
