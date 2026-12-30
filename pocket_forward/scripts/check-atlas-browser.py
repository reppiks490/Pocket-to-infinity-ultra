"""Native desktop/mobile checks; requires already installed Chromium."""
import os,tempfile,threading,zipfile,sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path("build-galaxy")
with tempfile.TemporaryDirectory(dir=base) as tmp:
 with zipfile.ZipFile(base/"pocket.zip") as z:z.extractall(tmp)
 sys.path.insert(0,str(Path(tmp).resolve()))
 import Launch
 with Launch.make_server() as server,sync_playwright() as pw:
  thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  try:
   browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"),headless=True)
   for mobile in (False,True):
    page=browser.new_page(viewport={"width":390 if mobile else 1366,"height":844 if mobile else 820},has_touch=mobile,is_mobile=mobile,reduced_motion="reduce")
    page.set_default_timeout(5000);page.goto("http://"+server.authority+"/");page.locator("#r0").wait_for()
    page.get_by_role("button",name="Mission Atlas").click();page.get_by_role("heading",name="Mission Atlas").wait_for()
    assert page.locator(".atlas-mission").count()==6
    page.get_by_role("button",name="Studio",exact=True).click();assert page.locator(".atlas-recipe-card").count()==12
    page.get_by_role("button",name="Inspect plan").click();assert json.loads(page.get_by_label("Recipe plan JSON").inner_text())["operation"]=="workflow_plan"
    page.get_by_role("button",name="Run locally").click()
    out=page.get_by_label("Recipe result JSON");out.wait_for();assert json.loads(out.inner_text())["steps"][1]["result"]["mae"]==0
    page.get_by_label("Recipe input JSON").fill('{"train":[3,5,7,9],"holdout":[10,12],"alpha":0.5,"beta":0.4}')
    assert out.is_hidden();assert page.get_by_role("button",name="Copy result").is_disabled()
    page.get_by_role("button",name="Reset sample").click()
    if mobile:
     assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
     assert page.get_by_role("button",name="Run locally").bounding_box()["height"]>=44
    page.screenshot(path=str(base/("atlas-phone.png" if mobile else "atlas-desktop.png")))
    page.get_by_role("button",name="Guided tours").click();page.get_by_role("button",name="Next",exact=True).click();assert "STEP 2" in page.locator(".atlas-tour").inner_text()
    page.get_by_role("button",name="Galaxy",exact=True).click();assert not page.locator("dialog[open]").count()
    page.close()
   browser.close()
  finally:server.shutdown();thread.join(timeout=5)
 print("Atlas native browser desktop/mobile PASS")
