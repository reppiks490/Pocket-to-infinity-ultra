# T-115 · Maker and Signal on Pocket

Meridian started from `c8f55250e70a19d0be9869c96f1f659dc63f4945` (T-114).
The branch incorporates main `24562fdd7b1f76a4e4aac23109a7c92a726f04eb`.
The initial CAD kernels are in b8395cb4c507f98d672949b31ad34130deb4a0e5.
The 106-tool workbench is in a8123e939ddf9bfc6f9e770a2087d879cf62d376.
The current archive's root name identifies the precise revision.

This checkpoint includes a standalone build, 115 Maker routes, a shared
gateway with 382 operations and a separate Home Screen candidate including
40 browser tools from Signal Lab. Run `python3 -I -B maker/build.py --check`
and `node maker/cli.mjs list` from the root with Python 3.12 and Node 22+.
See LETTER.md and REFERENCE.md for locally bundled data and licensing.
The first shared checkpoint was b7943185684a1b03fc2e98f86bd6245ee45632e2.
The next checkpoint adds verified ZIP import, upstream project editing, ten starter
projects, cache recovery, a stock benchmark, direct MCP parity for 115 tools
and the full regression. See evidence/verified.json and ../portable_unified/VERIFICATION.json.
Run `python3 -I -B maker/verify.py --full` with SciPy, NumPy, Chromium,
Playwright and pdftotext preinstalled. Meridian retains the lane for the new
symbol library. No deployment or changes to the shared launcher.

ea9d3793137fbefb6a4ab8e66227aa35ff9961cc passed the 382-operation regression.
This new checkpoint adds 266 licensed vector assets, three operations for
engraving and layout, a symbol picker and an explicit local project shelf.
The browser now has 158 tools, the Maker pack has 118 and the gateway
lists 385. See MARKS.md and symbol_data/ for the source and license.
The saved logs for 382 refer to ea9d379. Meridian is running the expanded
regression and finishing export improvements.
