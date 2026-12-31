# L20-H — **BLOCKED** actual Chromium portability proof

This is a reproducible **failure receipt**, not a successful browser proof. The only requested executable, `/usr/bin/chromium`, exists as a wrapper, but `--version` exited 127: its target `/usr/lib/chromium/chromium` is absent. Actual explicit Playwright 1.62.0 headless launch with browser sandbox enabled also failed on temporary artifact directory creation: EROFS read-only filesystem. No browser launched, no loopback server, module browser import, browser fixture comparison, DOM visibility, mobile/desktop viewport, horizontal overflow or screenshot verification occurred. No alternative browser, installer or sandbox bypass was attempted.

All four reviewed remote-readback ZIP SHA-256s and CRCs matched. The 13 literal fixture/source members were copied byte-identically into `inputs/` for independent evidence. Only reviewed literal CLI modules were executed in Node v24.24.0. L03-C, L09-C and L10-C exact synthetic CLI expected JSON bytes each matched on readback; static HTMLParser and XML checks of exact L19-B HTML observed 8 tables/captions, 23 column and 26 row scopes, 2 title/label-bearing SVGs, expected text and no active markup. These are separate static and Node facts; **not** evidence of browser rendering or device portability.

After extraction, from ZIP root:
```sh
sha256sum -c portable_lattice/l20/browser-proof/SHA256SUMS
python3 portable_lattice/l20/browser-proof/probe.py
# Optional on the same specified environment: reproduce executable/launch probe only.
python3 portable_lattice/l20/browser-proof/probe.py --attempt-chromium
```
The default probe verifies exact member hashes, runs the three pinned Node fixture CLIs and parses static HTML/XML. Optional launch probe uses only `/usr/bin/chromium`, headless, sandbox enabled; it intentionally does not perform any browser navigation even if a future launch succeeds. Exit 0 means diagnostic collection completed, not a browser pass. Review BLOCKER.json for the actual observed failure and not_run test states.

Remaining work requires a functioning authorized preinstalled Chromium executable and permitted browser runtime temp-directory creation. Then use an isolated fixed loopback allowlist and block external network requests; perform actual three module imports/fixture comparisons and static dashboard viewport, semantic/visible content and overflow checks. No claim of having done those unavailable steps. No installation, alternate provider, external access, or repository edits. Only synthetic fixtures included.

