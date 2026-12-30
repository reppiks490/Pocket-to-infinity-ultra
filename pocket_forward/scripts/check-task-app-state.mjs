import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {createServer} from "node:http";
import {existsSync} from "node:fs";
import {readFile} from "node:fs/promises";
import {fileURLToPath} from "node:url";
import {resolve} from "node:path";

const require = createRequire(import.meta.url);
const {chromium} = require("playwright");
const root = resolve(fileURLToPath(new URL("..", import.meta.url)));
const template = await readFile(resolve(root, "execution-bridge/task_app.html"), "utf8");
const model = {
  title: "<img src=x onerror=window.pocketXss=1> Local tasks",
  tracker: true,
  columns: ["Done", "Task"],
  rows: [{Done:false,Task:"Alpha"},{Done:false,Task:"Beta"}]
};
const html = template.replace("__POCKET_MODEL__", JSON.stringify(model).replaceAll("<", "\\u003c"));
const server = createServer((req, res) => {
  if (req.url !== "/tasks.html") {
    res.writeHead(404).end();
    return;
  }
  res.writeHead(200, {"content-type":"text/html; charset=utf-8"}).end(html);
});
await new Promise(resolveListen => server.listen(0, "127.0.0.1", resolveListen));
const address = server.address();
const configuredChromium = process.env.POCKET_CHROMIUM_PATH;
const systemChromium = ["/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome"].find(existsSync);
const browser = await chromium.launch({headless:true, chromiumSandbox:true, ...(configuredChromium || systemChromium ? {executablePath:configuredChromium || systemChromium} : {})});
try {
  const context = await browser.newContext({acceptDownloads:true});
  const page = await context.newPage();
  await page.goto(`http://127.0.0.1:${address.port}/tasks.html`);
  assert.equal(await page.locator("#persist").isChecked(), false, "local saving starts opt-in");
  assert.equal(await page.locator("img").count(), 0, "untrusted title is rendered as text");
  assert.equal(await page.evaluate(() => window.pocketXss), undefined);

  await page.locator("#search").fill("Alpha");
  const [visibleDownload] = await Promise.all([
    page.waitForEvent("download"), page.locator("#export-visible").click()
  ]);
  const visible = JSON.parse(await readFile(await visibleDownload.path(), "utf8"));
  assert.deepEqual(visible.map(row => row.Task), ["Alpha"], "visible export follows the filter");
  const [allDownload] = await Promise.all([
    page.waitForEvent("download"), page.locator("#export-all").click()
  ]);
  const all = JSON.parse(await readFile(await allDownload.path(), "utf8"));
  assert.deepEqual(all.map(row => row.Task), ["Alpha", "Beta"], "all-data export ignores the filter");

  await page.locator("#persist").check();
  await page.getByRole("checkbox", {name:"Complete Alpha"}).check();
  await page.locator("#search").fill("");
  await page.locator("#task").fill("Gamma <img src=x onerror=window.pocketXss=2>");
  await page.getByRole("button", {name:"Add task"}).click();
  await page.getByRole("button", {name:"Remove"}).nth(1).click();
  assert.equal(await page.locator("img").count(), 0, "edited task text remains inert");
  await page.reload();
  assert.equal(await page.locator("#persist").isChecked(), true, "explicit opt-in restores on reload");
  assert.deepEqual(await page.locator("tbody tr td:nth-child(2)").allTextContents(), [
    "Alpha", "Gamma <img src=x onerror=window.pocketXss=2>"
  ]);
  assert.equal(await page.getByRole("checkbox", {name:"Complete Alpha"}).isChecked(), true);

  await page.locator("#persist").uncheck();
  assert.equal(await page.evaluate(() => Object.keys(localStorage).filter(k => k.startsWith("pocket.task.")).length), 0,
    "opt-out removes saved user data");
  await page.reload();
  assert.equal(await page.locator("#persist").isChecked(), false);
  assert.deepEqual(await page.locator("tbody tr td:nth-child(2)").allTextContents(), ["Alpha", "Beta"]);

  await page.locator("#persist").check();
  await page.locator("#task").fill("Extra");
  await page.getByRole("button", {name:"Add task"}).click();
  await page.locator("#reset").click();
  assert.deepEqual(await page.locator("tbody tr td:nth-child(2)").allTextContents(), ["Alpha", "Beta"]);
  assert.equal(await page.locator("#persist").isChecked(), false);
  assert.equal(await page.evaluate(() => Object.keys(localStorage).filter(k => k.startsWith("pocket.task.")).length), 0,
    "reset clears saved data");

  const blocked = await context.newPage();
  await blocked.addInitScript(() => Object.defineProperty(window, "localStorage", {
    configurable:true, get() { throw new DOMException("blocked", "SecurityError"); }
  }));
  await blocked.goto(`http://127.0.0.1:${address.port}/tasks.html`);
  await blocked.locator("#persist").click();
  assert.equal(await blocked.locator("#persist").isChecked(), false, "storage denial leaves editing enabled");
  assert.match(await blocked.locator("#status").textContent(), /local saving is unavailable/);
  await blocked.locator("#task").fill("Still usable");
  await blocked.getByRole("button", {name:"Add task"}).click();
  assert.equal(await blocked.locator("tbody tr").count(), 3, "storage denial does not block task work");

  console.log("TASK_APP_STATE: PASS", JSON.stringify({
    visibleExportRows: visible.length,
    fullExportRows: all.length,
    persistence: "opt-in, reload, opt-out, reset",
    storageFailure: "editing remains available",
    htmlInjection: "inert"
  }));
} finally {
  await browser.close();
  await new Promise(resolveClose => server.close(resolveClose));
}
