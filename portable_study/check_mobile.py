"""Render the actual demonstration ZIP on desktop and narrow displays. Development only."""
import json
from pathlib import Path
import shutil
import sys
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def main():
    path = Path(sys.argv[1])
    with ZipFile(path) as z:
        raw = z.read("report.html")
        study = json.loads(z.read("study.json"))
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"), headless=True)
        for width in [320,390,768,1280]:
            page = browser.new_page(viewport={"width":width,"height":900},
                                    has_touch=width<768, offline=True, java_script_enabled=False)
            external = []
            page.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) else None)
            page.set_content(raw.decode("utf-8"))
            assert page.locator("h1").inner_text() == study["title"]
            assert page.locator("body").evaluate("(e) => e.scrollWidth") <= width
            assert page.locator("img").evaluate("(e) => e.complete && e.naturalWidth > 0")
            assert page.locator('article').count() == len(study['evidence'])
            rows = page.locator('section').filter(has=page.get_by_text('Change by pair',exact=True))
            assert rows.locator('tbody tr:visible').count() == 12
            if width < 768:
                heading = page.get_by_text('Reproduce the fuzzy query regression', exact=True)
                assert heading.bounding_box()['width'] >= width - 80, 'Task label is cramped'
                assert page.get_by_text("fuzzy", exact=False).count() >= 2
            if len(sys.argv)>2 and width in (390,1280):
                page.screenshot(path=str(Path(sys.argv[2])/f'study-{width}.png'),full_page=True)
            page.get_by_label("Show only regressions").check()
            assert rows.locator('tbody tr:visible').count()==1
            assert "fuzzy" in rows.locator('tbody tr:visible').inner_text()
            page.get_by_label("Show only regressions").uncheck()
            assert rows.locator('tbody tr:visible').count()==12
            assert external == []
            results.append(dict(width=width,visible=12,flagged=1,network_requests=0))
            page.close()
        browser.close()
    print(json.dumps(results))


if __name__=='__main__':
    main()
