import os
os.environ["BROWSER_USE_SETUP_LOGGING"] = "false"
os.environ["ANONYMIZED_TELEMETRY"] = "false"
import importlib.metadata as md
# 1.0 API: lazy top-level exports (dir() does not list them); no launch, no keys.
from browser_use import Agent, Browser, Tools
assert Agent is not None and Browser is not None
tools = Tools()
browser = Browser("chromium", headless=True)  # config-only ctor; start() never called
assert browser.kind == "chromium" and browser.headless is True
print("PASS browser-use", md.version("browser-use"),
      "constructed Tools+Browser('chromium',headless=True) not started",
      type(tools).__name__, type(browser).__name__)
