import importlib.metadata as md, inspect, tempfile, os
import sec_edgar_downloader._Downloader as _dlmod
_dlmod.get_ticker_to_cik_mapping=lambda ua: {"SMOKE": "0000000001"}
from sec_edgar_downloader import Downloader
sig=str(inspect.signature(Downloader.__init__))
try:
    d=Downloader("Pocket Smoke Co","smoke@example.com",download_folder=tempfile.mkdtemp(prefix="sec-"))
    how="Downloader(company,email,download_folder=tmp) constructed"
except TypeError:
    d=Downloader("Pocket Smoke Co","smoke@example.com"); how="Downloader(company,email) constructed"
methods=[m for m in ("get","download") if hasattr(d,m)]
print("PASS sec-edgar-downloader", md.version("sec-edgar-downloader"), how, "methods", methods, "init", sig[:200])
print("QUALIFICATION: construction-only with ticker-mapping fetch mocked offline (real constructor fetches SEC mapping over network); no SEC fetch, synthetic identity")
