# Pocket portable verification and host compatibility
Use only the original owner-provided archive and separately supplied SHA-256 pin. Verify.py is also included for usability; running an untrusted archive's verifier is not an independent security check. Prefer a trusted verifier copy from the release source.

With Python 3.10+ (no packages/install required), inspect a downloaded ZIP without running its source:
```sh
python3 -I -B Verify.py --archive pocket.zip --expected-archive-sha256 <trusted-sha256>
```
Add `--smoke` only after independently verifying the expected archive digest. The smoke creates a new temporary extraction and executes only the known local bundled server using a fixed isolated Python argv. It enumerates route types and tests actual local math, hash, Unicode text round-trip and workflow execution; an external request is planned but not fetched. It checks denied write, invalid input and final byte-for-byte source integrity. It does not prove that external routes remain available or any other host entitlement.

For a fresh extracted folder:
```sh
python3 -I -B Verify.py --root "/absolute/path/Pocket" --expected-manifest-sha256 <trusted-manifest-sha256> --smoke
python3 -I -B Verify.py --root "/absolute/path/Pocket" --expected-manifest-sha256 <trusted-manifest-sha256> --host-config
```
The last command prints a generic MCP client JSON snippet with the absolute selected Python interpreter (preserving its symlink/virtual environment), fixed `-I -B` flags and absolute MCPLaunch.py path. It does not write any host settings, register a plugin or install dependencies. Use that explicit config only where your local MCP client supports it, preserving any existing settings. The plugin identity remains unchanged; mcp.json uses the same fixed `-I -B` MCPLaunch.py entry point with host-expanded `${PLUGIN_ROOT}`. This protects against ambient PYTHONPATH and user-site imports but still requires a trusted Python interpreter. The snippet is for a local MCP client that explicitly supports launching local stdio. It does not grant Free-tier or hosted ChatGPT connector access; a cloud/free plan can use only the integrations that its host actually authorizes.

| Surface | What this verifies | What it does not |
|---|---|---|
| Python local stdio | initialize, list, actual local calls, two-step workflow, denial controls | Host import/registration, provider/network availability |
| Desktop launchers | hashed file bytes and structure | Actual Windows or macOS launch on their OS |
| Galaxy HTML | verified ZIP member | Browser/PWA feature behavior |
| Local MCP client | absolute safe fixed argv snippet | Installed client config or OS entitlement |
| Hosted Pocket | same public source release at time of download | Hosted owner execution, credentials, free/paid plan access |
| Catalog | local bounded route list separate from catalog | Listed discovery records are not executions |

Archive verification hashes and extracts the same immutable bounded byte snapshot (up to 64 MiB compressed input); replacing the source file while extraction is underway cannot combine one archive digest with different extracted bytes. The original archive is not modified. Directory verification is still a separate operation on an owner-controlled clean extraction.

The verifier checks exact manifest members, SHA-256, path containment, no symlinks/hardlinks, no duplicated/case-fold alias paths, reserved Windows names, bounded sizes and exact expected MCP command/arguments. A matching self-contained manifest alone does not establish authenticity. This tool does not modify the original ZIP, any host config, identity, permissions or production data. Use a clean extraction; existing logs, caches, extra files and unlisted empty directories are refused. An unreadable or failed directory traversal also refuses instead of silently verifying a partial tree. The allowed directory names are exactly the parents of listed manifest files. The catalog and installed runtime vary by release, so use measured route list rather than stale hard-coded counts.

## Desk launcher acceptance, without opening a browser
After pin verification, optionally append `--desktop-smoke` to the archive or extracted-folder verification command (and combine it with `--smoke` for both surfaces). It runs the actual bundled local HTTP server on a fresh random loopback port and performs one real summary calculation, checks security headers and token injection, checks cross-origin/host/token refusal and malformed/oversized/unknown requests, and stops the server. No external provider is called, no browser is opened, and no host settings are touched. It requires a permitted local loopback socket; if unavailable, the result is a refusal rather than a claim of compatibility. Actual Windows/macOS installation and external client entitlement remain unverified.

The MCP stdio wire is UTF-8 regardless of the host process text/code-page setting. On POSIX, run `sh Launch.command --no-browser` to start the loopback service without opening a browser; the flag is forwarded to the Python launcher. On Windows, use `py -3 -I -B Launch.py --no-browser` directly. The POSIX shell and simulated ASCII/CP1252 pipe tests do not establish native Windows or macOS installation.

Portable smoke discovers the actual route count before checking exactly the required 100-entry pages (up to 5,000 routes and the existing 8 MB response cap). It rejects missing/duplicate entries or count/first-page drift across fresh local processes. This validates the enumerated catalog, not execution of every listed route.

## Small-file ZIP handoff (for phone upload limits)

If a full ZIP exceeds a phone's file upload limit, use the fixed, offline standard-library transfer helper on an authorized local computer with Python 3.10+:

```sh
python3 -I -B Transfer.py split full.zip new-parts-folder --expected-sha256 <independent-original-sha256>
python3 -I -B Transfer.py check new-parts-folder --expected-sha256 <independent-original-sha256> --expected-manifest-sha256 <original-manifest-sha256>
python3 -I -B Transfer.py join new-parts-folder rebuilt.zip --expected-sha256 <independent-original-sha256> --expected-manifest-sha256 <original-manifest-sha256>
```

Split creates a new folder only, with numbered binary pieces no larger than 4 MiB (choose 1–4 MiB with `--part-mib`) and a small PARTS.json. Send the manifest and every numbered piece; retain the original whole SHA-256 in your trusted message or release record. Join requires that independent SHA and validates each piece, order, count, size and full hash before creating a new output. It does not unzip, execute or upload anything. It refuses existing destinations, missing or extra files, malformed manifests, mismatched bytes and unsupported no-clobber output filesystems. A failed split may leave an incomplete newly created folder without PARTS.json; use a fresh folder. Join temporarily needs enough disk space for the full reconstructed ZIP; no hardlink support means choose a different local filesystem. Tested Linux; native Windows/macOS behavior is not yet independently established. A phone upload limit does not prove a host can install or execute the reconstructed package.

`check` verifies received pieces without reassembling or writing anything. COMPLETE requires the independently pinned whole archive hash, exact part count, every individual size/hash, and no unexpected files. INCOMPLETE lists missing, invalid and unexpected file names; transfer only the indicated missing or invalid pieces from the correct build. Keep the independent original archive SHA separate from the parts folder. A receipt is a local read at that moment, not approval to execute the archive. Run join and normal package verification afterward.
