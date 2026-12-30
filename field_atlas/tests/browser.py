"""Drive the self-contained file with a sandboxed local browser, with networking offline.
Only synthetic input. Use a preinstalled, reviewed Playwright and Chromium.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse
import csv
import hashlib
import io
import json
import math
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

def sha(data):
    return hashlib.sha256(data).hexdigest()


def download(page, button):
    with page.expect_download(timeout=12000) as saved:
        page.locator(button).click()
    d=saved.value
    assert not d.failure()
    data=d.path().read_bytes()
    assert data
    return d.suggested_filename,data


def verify_pack(data,expected):
    assert sha(data)==expected
    with ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        assert all(Path(n).name==n for n in z.namelist())
        members={n:z.read(n) for n in z.namelist()}
        sums=members.pop("SHA256SUMS.txt").decode().splitlines()
        assert {n:sha(b) for n,b in members.items()}=={
            n:checksum for checksum,n in (r.split("  ",1) for r in sums)}
        plan=json.loads(members["field-plan.json"])
        assert len(plan["jobs"])+len(plan["omitted"])==10
        assert not plan["omitted"]
        for job in plan["jobs"]:
            assert job["receipt"]["externalActions"]==0
            if job["filename"]:
                assert job["filename"] in members
        for name,content in members.items():
            if name.endswith(".svg"):
                assert ET.fromstring(content).tag=="{http://www.w3.org/2000/svg}svg"
            if name.endswith(".html"):
                assert b"Asia/Tokyo" in content and b"<script" not in content
            if name.endswith(".csv"):
                rows=list(csv.DictReader(io.StringIO(content.decode())))
                assert len(rows)==30 and rows[0]["date"]=="2026-12-30"
                assert 550<float(rows[0]["daylightMinutes"])<610
            if name.endswith(".ics"):
                assert content.startswith(b"BEGIN:VCALENDAR\r\n") and b"BEGIN:VEVENT" in content
                assert b"ATTENDEE" not in content and b"BEGIN:VALARM" not in content
                assert max(map(len,content.split(b"\r\n")))<=75
        route=json.loads(members["field-route.geojson"])["features"][0]["geometry"]
        assert route["type"]=="MultiLineString" and len(route["coordinates"])==2
        assert all(abs(a[0]-b[0])<=180 for line in route["coordinates"] for a,b in zip(line,line[1:]))
        assert len(members)==10
        return {k:sha(v) for k,v in members.items()}


def set_input(page,selector,value):
    el=page.locator(selector)
    el.fill(value)
    el.dispatch_event("change")


def interactions(page,save):
    checks=[]
    def click(query):
        el=page.locator(query)
        el.scroll_into_view_if_needed()
        el.tap()
    def city(query):
        click("#location")
        page.locator("#place-query").fill(query)
        click('[data-place="0"]')
        assert not page.locator("#place-dialog").is_visible()
    def visible(selector):
        return page.locator(selector).is_visible()
    def text(selector):
        return page.locator(selector).inner_text()

    loc=page.locator
    set_input(page,"#date","2026-12-30")
    set_input(page,"#time","16:30")
    click("#open-exports")
    name,data=download(page,"#save-pack")
    assert name=="pocket-field-2026-12-30.zip"
    hashes=verify_pack(data,text("#pack-status code").split()[-1])
    assert download(page,"#pack-link")== (name,data)
    if save:
        with save.open("xb") as f:
            f.write(data)
    click("#export-dialog [data-close]")
    checks+=["zip download twice","zip CRC, complete entry hashes, calendar, HTML, map, CSV and SVG readback"]
    filename,guide=download(page,"#primary")
    assert sha(guide)==hashes[filename]
    assert page.evaluate("""() => {const c=document.querySelector('#planet');
        const p=c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data;
        return p[3]>245 && p[2]>10;}""")
    first=loc("#planet").get_attribute("aria-label")
    loc("#control-surface").press("ArrowRight")
    page.wait_for_function("v=>document.querySelector('#planet').ariaLabel!==v",arg=first)
    click("#stage-action")
    page.wait_for_function("v=>document.querySelector('#planet').ariaLabel===v",arg=first)
    click("#expand")
    assert visible(".stage.full")
    page.keyboard.press("Escape")
    assert not visible(".stage.full")
    click("#control-surface")
    click('[data-use="point"]')
    assert text("#city")=="Selected point" and "UTC" in text("#region")
    checks+=["canvas rendered","keyboard rotation and recenter","full map escape","touch inverse projection"]
    city("New York")
    assert "New York" in text("#city")
    set_input(page,"#date","2026-11-01")
    set_input(page,"#time","01:30")
    assert visible("#fold") and loc("#open-exports").is_disabled()
    loc("#fold").select_option("earlier")
    assert "UTC-04:00" in text("#region") and not visible("#invalid")
    loc("#fold").select_option("later")
    assert "UTC-05:00" in text("#region") and loc("#scrub").get_attribute("max")=="1499"
    set_input(page,"#date","2026-03-08")
    set_input(page,"#time","02:30")
    assert visible("#invalid") and loc("#primary").is_disabled()
    set_input(page,"#time","03:30")
    assert not visible("#invalid") and loc("#scrub").get_attribute("max")=="1379"
    loc("#scrub").press("ArrowLeft")
    page.wait_for_function("()=>document.querySelector('#time').value==='03:29'")
    checks+=["repeated hour both offsets","skipped hour blocked","23 and 25 h slider","scrub by keyboard"]
    set_input(page,"#date","2026-01-09")
    set_input(page,"#time","22:00")
    click('[data-view="sky"]')
    assert visible("#sky-view svg")
    click("#sky-view")
    assert visible("#objects") and "within 5" in text("#object-status")
    click("#objects [data-close]")
    click("#open-objects")
    click('[data-type="messier"]')
    assert "109 matches" in text("#object-status")
    loc("#object-query").fill("Andromeda Galaxy")
    click('#object-list [data-target="M31"]')
    assert "Andromeda Galaxy" in text("#readings") and loc("#target-input").input_value()=="M31"
    click("#open-finder")
    loc("#chart-width").select_option("5")
    page.wait_for_function("()=>document.querySelector('#chart-preview').naturalWidth===960 && !document.querySelector('#save-finder').disabled")
    assert "5°" in text("#chart-status")
    name_finder,finder=download(page,"#save-finder")
    assert name_finder=="field-finder.svg" and b"CC BY-SA 4.0" in finder and b"Andromeda Galaxy" in finder
    assert ET.fromstring(finder).tag.endswith("svg")
    click("#finder [data-close]")
    click("#open-exports")
    _,bundle=download(page,"#save-pack")
    with ZipFile(io.BytesIO(bundle)) as z:
        assert z.testzip() is None and "field-finder.svg" in z.namelist()
        manifest=z.read("SHA256SUMS.txt").decode()
        assert sha(z.read("field-finder.svg"))+"  field-finder.svg" in manifest
        assert b"OpenNGC" in z.read("field-plan.json")
    click("#export-dialog [data-close]")
    checks+=["sky selection","Messier and alias lookup","5 degree finder download","catalog ZIP and attribution"]
    loc("#target-input").fill("Sirius")
    click("#choose-target")
    assert "Sirius now" in text("#readings")
    click("#compare")
    assert loc("[data-night]").count()==7
    click('[data-night="2026-01-11"]')
    assert loc("#date").input_value()=="2026-01-11"
    filename,chart=download(page,"#primary")
    assert filename.endswith(".svg") and b"Sirius" in chart and ET.fromstring(chart).tag.endswith("svg")
    checks+=["target selection","seven-night comparison","sky chart download"]
    click('[data-view="route"]')
    click("#add-stop")
    loc("#place-query").fill("San Francisco, CA, US")
    click('[data-place="0"]')
    assert loc("[data-stop]").count()==3
    click("#optimize")
    click("#stage-action")
    assert visible("#flat-view svg")
    click('[data-remove="2"]')
    assert loc("[data-stop]").count()==2
    click("#stage-action")
    assert visible("#planet")
    checks+=["stop insert, optimize, remove","switch route projections"]
    click("#tools")
    loc("#request").fill("Forecast for Tokyo")
    click("#ask-form button")
    assert "provider" in text("#assistant-note") and loc("#tool-list button").count()==0
    loc("#request").fill("How far is Tokyo from Seattle?")
    click("#ask-form button")
    loc("#tool-output pre").wait_for()
    assert "field.distance" in text("#tool-name")
    result=json.loads(text("#tool-output pre"))
    assert 7600<result["km"]<7900
    _,record=download(page,"[data-json]")
    assert json.loads(record)["result"]==result
    click("#raw-editor summary")
    loc("#raw").fill('{"from":"A","from":"B"}')
    click("#run-tool")
    assert visible("#tool-error") and "unique" in text("#tool-error")
    loc("#raw").fill('{"from":"Tokyo","to":"Seattle"}')
    click("#run-tool")
    loc("#tool-output pre").wait_for()
    assert json.loads(text("#tool-output pre"))==result
    click("#back-tools")
    loc("#request").fill("field.star_chart")
    click('[data-name="field.star_chart"]')
    click("#use-example")
    click("#run-tool")
    page.wait_for_function("()=>document.querySelector('#tool-output img')?.naturalWidth>0")
    click("#tool-dialog [data-close]")
    checks+=["missing provider","plain question and JSON download","duplicate input blocked","recover and repeat","SVG preview"]
    click('[data-view="earth"]')
    click("#location");click("#manual summary")
    loc("#lat").fill("91");loc("#lon").fill("32");click("#use-point")
    assert visible("#place-error")
    loc("#lat").fill("78.22");loc("#lon").fill("15.65");loc("#zone").fill("Arctic/Longyearbyen")
    click("#use-point")
    set_input(page,"#date","2026-06-21")
    assert "24h" in text("#light-total")
    click("#open-exports");click('[data-file="dark"]')
    assert visible("#export-error") and "No qualifying" in text("#export-error")
    _,polar=download(page,"#save-pack")
    with ZipFile(io.BytesIO(polar)) as z:
        omitted=json.loads(z.read("field-plan.json"))["omitted"]
        assert {item["arguments"]["mode"] for item in omitted}>={"target","dark"}
    click("#export-dialog [data-close]")
    checks+=["coordinate validation and recovery","polar daylight","missing night omitted with explanation"]
    return {"checks":checks,"sampleZip":{"name":name,"sha256":sha(data),"bytes":len(data),"payloads":hashes}}


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("file",type=Path)
    args.add_argument("--chromium",required=True)
    args.add_argument("--save",type=Path,help="Optional new file for the verified Tokyo sample ZIP")
    opts=args.parse_args()
    assert __debug__, "Assertions must be enabled for verification"
    root=opts.file.resolve()
    url=root.as_uri()
    report={"htmlSha256":sha(root.read_bytes()),"network":"offline","dimensions":[]}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=opts.chromium,chromium_sandbox=True,
            args=["--disable-background-networking","--disable-dev-shm-usage","--no-first-run"])
        report["browser"]="Chromium "+browser.version
        for w,h in [(390,844),(320,640),(768,1024),(844,390),(1392,890)]:
            mobile=w<=844
            page=browser.new_page(viewport={"width":w,"height":h},offline=True,is_mobile=mobile,
                has_touch=mobile,accept_downloads=True,locale="en-US",timezone_id="UTC")
            page.set_default_timeout(4600)
            faults=[]
            page.on("pageerror",lambda e:faults.append(str(e)[:180]))
            page.on("console",lambda e:faults.append(e.text[:180]) if e.type=="error" else None)
            page.on("request",lambda r:faults.append("nonlocal request") if r.url!=url and not r.url.startswith(("data:","blob:")) else None)
            page.goto(url)
            page.wait_for_function("()=>window.PocketField && document.getElementById('planet').ariaLabel?.includes('Center')")
            n=page.evaluate("PocketField.list().length")
            assert int(page.locator("#tool-count").text_content())==n
            if w==390:
                calls=page.evaluate("""async () => {
                    const api=window.PocketField,checks=[];
                    for(const t of api.list()){
                      const result=await api.call(t.name,api.get(t.name).example);
                      if (!result.ok || result.receipt.externalActions!==0) throw Error(t.name);
                      checks.push({name:t.name,...result.receipt});
                    }
                    return checks;
                }""")
                assert len(calls)==len({r["name"] for r in calls})==n
                report["invocations"]=calls
                report.update(interactions(page,opts.save))
            for view in ("earth","sky","route"):
                page.locator('[data-view="'+view+'"]').click()
                assert page.locator("#main").get_attribute("data-mode")==view
                assert page.locator("#invalid").is_hidden()
                sizes=page.evaluate("[innerWidth, document.documentElement.scrollWidth]")
                assert sizes[0]==w and sizes[1]<=w+1,(w,view,sizes)
            assert not faults,faults
            report["dimensions"].append({"width":w,"height":h,"touch":mobile,"views":3,"layoutOverflow":False})
            page.close()
        browser.close()
    report.update(ok=True,pageErrors=0,nonlocalRequests=0)
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    main()
