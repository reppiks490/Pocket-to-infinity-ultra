# Implementation and verification

## Origin

The study work began on reppiks490/Pocket-to-infinity-ultra at
`3b0f7444344d7afb2483d341b60ccd6e434c5c94`. It incorporates concurrent
main through at least `3d31488e7d2bbeea858283c94666c7dd11d162d0`.
All new implementation files are project work. No provider, model, key,
downloaded plugin implementation or outside archive is required for Lite.

- `study_evidence.py` adapts the first-party whitespace and page locator design
  from the earlier Pocket recovery work, file SHA-256
  `01fbf9f4b82e3aadccf4faff366bc317e0654a027c4eda5f577c20a611501134`
  at `execution-bridge/reliability_evidence.py`. It adds overlap detection,
  whole-page numeric boundaries, original span and page hashes and rate checking.
  The existing portable_text module checks exact excerpts in a single text.
- `paired.py` uses an independent implementation of paired t intervals via
  trigonometric substitution and a recurrence for the integrated cosine power.
  Sign tails use integer binomial coefficients. Compare against SciPy across
  all 499 supported sample sizes. This differs from the existing time series
  paired loss comparison and two-sample independent estimates.
- `roadmap.py` extends the use case of the existing precedence-only project tool
  by accounting for owner availability and actual work dates. Draw.io XML uses
  editable vertices and edges. SVG retains editable text and bars.
- The Excel, Word and mobile outputs share the same analysis. They add
  coordinated report creation to Pocket's existing general document tools.
  The release contains original synthetic data and generated demonstration files.
  The recovery archive, local installations, credential material, provider data
  and production workspaces are excluded.
- The offline core, portable scripts and legacy tests in this handoff come
  from the same repository. The top-level dispatcher adds a study subcommand.
  Four study interfaces are reported separately from existing inventories.
  There are zero new third-party activations.

## Environment and licenses

The repository owner retains the project's source rights. No new public
license grant is made. Use the repository's terms for its existing files.
The following dependencies are supplied by the host. No library code is
vendored. See [requirements.txt](requirements.txt) and
[requirements-test.txt](requirements-test.txt) for tested versions.

| Purpose | Host package or service | Upstream license or terms |
|---|---|---|
| Runtime | [Python](https://docs.python.org/3/license.html) 3.11+ | PSF |
| Full Word | [python-docx](https://github.com/python-openxml/python-docx) | MIT |
| Word XML | [lxml](https://lxml.de/copyright.html) | BSD, with its upstream notices |
| Python typing | [typing_extensions](https://github.com/python/typing_extensions) | PSF |
| Full Excel | [XlsxWriter](https://github.com/jmcnamara/XlsxWriter) | BSD-2-Clause |
| Independent Excel reader | [openpyxl](https://openpyxl.readthedocs.io/) and et_xmlfile | MIT |
| Numerical oracles | [NumPy](https://numpy.org/doc/stable/license.html) and [SciPy](https://scipy.org/) | BSD-3-Clause and bundled notices |
| Browser verification | [Playwright](https://playwright.dev/python/) and system Chromium | Apache-2.0 and Chromium notices |
| Existing offline core and sweep | Node 22+ | MIT and bundled notices |

## Reproduce

From the handoff root, on Linux with the listed test dependencies and system
Chromium, run the following commands. The last command additionally requires
Bash, Node, user and network namespaces, gzip and zstd.

```sh
python3 -I -B -m unittest discover -s portable_study -v
python3 -I -B -S portable_study/compare_tasks.py
python3 -I -B -S portable_study/compare_session.py
python3 -I -B pocket.py study demo --out result.zip
python3 -I -B pocket.py study verify < result.zip
python3 -I -B portable_study/check_mobile.py result.zip
bash tests/verify.sh
```

Office tests examine native document content, formula definitions, cached
values, package relationships and chart XML. Word visual pagination, Excel
recalculation in the desktop application, and interactive editing in draw.io
were not tested. Workbook formulas and the dashboard respond to numeric edits
to the existing rows. Preserve unique IDs and regenerate the study to change
the number of pairs. Untrusted source prose is literal data. Quote support
and the optional arithmetic check do not entail semantic fact checking.
