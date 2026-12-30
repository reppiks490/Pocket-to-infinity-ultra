"""Native desktop/mobile Chromium checks for generated offline Atlas; HTTP(S) blocked."""
import pathlib,os
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1];PAGE=ROOT/'star-atlas/dist/Pocket-Atlas.html'
with sync_playwright() as pw:
 browser=pw.chromium.launch(chromium_sandbox=True,executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),headless=True)
 for phone in (False,True):
  page=browser.new_page(viewport={'width':390 if phone else 1366,'height':844 if phone else 820},has_touch=phone,is_mobile=phone,reduced_motion='reduce',device_scale_factor=1)
  page.set_default_timeout(8000);network=[];errors=[]
  page.route('http**',lambda route:(network.append(route.request.url),route.abort()))
  page.on('pageerror',lambda error:errors.append(str(error)))
  page.goto(PAGE.as_uri(),wait_until='domcontentloaded');page.locator('#repo-lab-open').wait_for(state='visible')
  opener=page.get_by_role('button',name='Repository lab',exact=True);assert opener.bounding_box()['height']>=40
  n0=len(network);opener.click();dialog=page.locator('#repo-lab');assert dialog.evaluate('(e)=>e.open')
  query=page.get_by_role('searchbox',name='Search repositories');assert page.evaluate('document.activeElement.id')=='repo-query'
  assert page.locator('#repo-grid .repo-card').count()==150
  assert '150 of 150' in page.locator('#repo-count').inner_text()
  assert '24 already-listed' in page.locator('#repo-provenance').inner_text() and '126 additional' in page.locator('#repo-provenance').inner_text()
  assert page.locator('#repo-grid .repo-status.setup_required').count()==150
  assert page.locator('#repo-grid .repo-status.verified_portable,#repo-grid .repo-status.authorized_connected').count()==0
  query.fill('langgraph');assert page.locator('#repo-grid .repo-card').count()==1
  card=page.get_by_role('button',name='Inspect repository langchain-ai/langgraph',exact=True);card.click()
  detail=page.locator('#repo-detail');assert detail.is_visible();assert 'Setup required' in detail.inner_text()
  links=detail.locator('a[href]');assert links.count()==2
  assert all(links.nth(i).get_attribute('href').startswith('https://github.com/langchain-ai/langgraph/') for i in range(2))
  assert 'Recorded README SHA-256' in detail.inner_text() and 'do not run anything' in detail.inner_text()
  assert not detail.get_by_text('Open Codespace',exact=True).count()
  page.keyboard.press('Escape');assert detail.is_hidden() and dialog.evaluate('(e)=>e.open')
  query.fill('');page.get_by_label('Filter by domain').select_option('LLM systems');assert page.locator('#repo-grid .repo-card').count()==15
  query.fill('zzzzzzzzzz');assert page.locator('#repo-empty').is_visible();assert page.locator('#repo-grid .repo-card').count()==0
  query.fill('');page.get_by_label('Filter by domain').select_option('')
  assert page.locator('#repo-grid .repo-card').count()==150
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  if phone:assert page.get_by_role('button',name='Close repository lab').bounding_box()['height']>=44
  page.screenshot(path=str(ROOT/('repolab-phone.png' if phone else 'repolab-desktop.png')))
  page.keyboard.press('Escape');assert not dialog.evaluate('(e)=>e.open')
  page.wait_for_function("document.activeElement.id==='repo-lab-open'")
  assert opener.get_attribute('aria-expanded')=='false';assert len(network)==n0,(network[n0:])
  page.get_by_role('button',name='Missions',exact=True).click();assert page.locator('#missions-root').is_visible()
  page.get_by_role('button',name='Galaxy',exact=True).click();assert page.locator('#workspace').is_visible()
  assert not errors,errors
  print(('phone' if phone else 'desktop')+' actual Chromium: 150 cards, search/filter/empty/selection, exact links, focus/Escape, independent navigation, zero deck network, no page errors PASS',flush=True)
  page.close()
 browser.close()
