"""Optional real-browser integration test. Requires Playwright with Chromium."""
import json
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1320, "height": 950})
        page.set_default_timeout(8500)
        errors, network = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda req: network.append(req.url)
                if req.url.startswith(("http:", "https:")) and not req.url.startswith(url + "/") else None)
        page.goto(url)
        find = page.locator
        button = lambda name: page.get_by_role("button", name=name, exact=True)
        expect(find("#editor h2")).to_have_text("sales.dashboard")
        find("#query").fill("Build a sales dashboard")
        button("Find tools for this goal").click()
        expect(find("#items button").first).to_contain_text("sales.dashboard")
        find("#query").fill("")
        page.get_by_text("Compare with another tool", exact=True).click()
        button("Compare tools").click()
        expect(find("#editor details pre").last).to_contain_text('"passed": 1')
        page.get_by_text("Compare with another tool", exact=True).click()
        button("Check plan").click()
        expect(find("#results h2")).to_have_text("Execution plan")
        button("Run").click()
        expect(find("#results h2")).to_have_text("Run result")
        frame = page.frame_locator("#results iframe")
        expect(frame.locator("body")).to_contain_text("480")
        expect(frame.locator("#rows tr")).to_have_count(2)
        frame.locator("#amount").click()
        expect(frame.locator("#rows tr").first).to_contain_text("220")
        page.get_by_text("Review a handoff", exact=True).click()
        page.get_by_label("Destination", exact=True).fill("Local rehearsal")
        page.get_by_label("Audience", exact=True).fill("Example reviewer")
        button("Preview handoff").click()
        button("Record approval").click()
        expect(find("#results")).to_contain_text("Local approval recorded")
        button("Test lost response").click()
        expect(find("#results")).to_contain_text("Recovered after a simulated timeout")
        button("Accept locally").click()
        expect(find("#results")).to_contain_text("Already accepted locally")
        with page.expect_download() as download:
            button("Download run JSON").click()
        receipt = json.loads(download.value.path().read_text("utf8"))
        assert receipt["result"]["total"] == 480
        page.get_by_text("Save as a reusable tool", exact=True).click()
        page.get_by_label("Tool name", exact=True).fill("browser-sales")
        page.get_by_label("Description", exact=True).fill("Browser test dashboard")
        button("Save tool").click()
        expect(find("#editor h2")).to_have_text("saved.browser-sales")
        button("Test tool").click()
        expect(find("#status")).to_contain_text("matched")
        button("Versions").click()
        expect(find("#editor")).to_contain_text("Current")
        page.on("dialog", lambda d: d.accept())
        with page.expect_response(lambda r: r.url == url + "/api") as outgoing, page.expect_download() as pack:
            button("Export pack").click()
        exact = outgoing.value.json()["result"]
        assert isinstance(exact, str)
        assert pack.value.path().read_bytes() == exact.encode("utf8")
        with page.expect_request(lambda r: r.url == url + "/api") as incoming:
            find("#pack").set_input_files(str(pack.value.path()))
        assert incoming.value.post_data_json == {"action": "import_text", "text": exact}
        expect(find("#status")).to_contain_text("Imported")
        print("PASS dashboard, receipt, save, test, versions, export, import")
        button("Workflows").click()
        find("#items button").filter(has_text="Workshop launch").click()
        button("Run").click()
        expect(find("#results")).to_contain_text("56 places available")
        inputs = page.get_by_label("Inputs · JSON", exact=True)
        original = json.loads(inputs.input_value())
        inputs.fill(json.dumps(dict(original, capacity=200)))
        button("Run").click()
        expect(find("#results")).to_contain_text("16 places available")
        expect(find("#results")).to_contain_text("Reused")
        button("History").click()
        button("Reopen inputs").click()
        expect(find("#editor h2")).to_have_text("Reopened workflow")
        print("PASS incremental workflow replay and history")
        button("Memory").click()
        page.get_by_label("Title", exact=True).fill("Attendance")
        page.get_by_label("Note", exact=True).fill("Review attendance <b>before</b> launch")
        button("Save note").click()
        expect(find("#editor pre")).to_have_text("Review attendance <b>before</b> launch")
        assert find("#editor pre b").count() == 0
        find("#query").fill("no-such-phrase")
        expect(find("#count")).to_have_text("0 items")
        find("#query").fill("attendance")
        expect(find("#count")).to_have_text("1 item")
        print("PASS local notes, literal rendering and search")
        button("Foundry").click()
        find("#items button").filter(has_text="studio.orbit").click()
        button("Run").click()
        expect(find('#results a[download="orbit.obj"]')).to_have_count(1)
        expect(page.frame_locator("#results iframe").locator("canvas").first).to_be_visible()
        print("PASS 3D preview with separate OBJ attachment")
        for width in (320, 390, 820, 1360):
            page.set_viewport_size({"width": width, "height": 820})
            for tab in ("Foundry", "Workflows", "History", "Memory"):
                button(tab).click()
                expect(find("nav button[aria-current]")).to_have_text(tab)
                page.wait_for_selector("main:not([aria-busy])")
                delta = page.evaluate("document.documentElement.scrollWidth - innerWidth")
                assert delta <= 1, (tab, width, delta)
        assert not errors and not network, (errors, network)
        print("PASS four widths, no page errors or outside requests")
        browser.close()

def main():
    with tempfile.TemporaryDirectory(prefix="pocket-web-check-") as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        process = subprocess.Popen(
            [sys.executable, "-I", "-B", "pocket.py", "foundry", "serve",
             "--port", str(port), "--db", str(Path(tmp) / "test.sqlite3")],
            cwd=ROOT,
        )
        try:
            for _ in range(100):
                if process.poll() is not None:
                    raise RuntimeError("Local test server exited unexpectedly")
                try:
                    with urlopen(url, timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Local test server failed to start")
            check(url)
        finally:
            process.terminate()
            process.wait(timeout=10)


if __name__ == "__main__":
    main()
