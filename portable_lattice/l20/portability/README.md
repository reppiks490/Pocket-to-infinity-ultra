# L20-D — independent runtime portability evidence

No product source changes. This is an observed **Linux runtime matrix**
for exact, previously reviewed L20 and L20-B archives, from the existing
GitHub remote-readback byte copies. Claim issue #1 comment 8244551223.
Original archives are not copied or replaced in this evidence ZIP:

| Source | Exact SHA-256 | Bytes | Members |
|---|---|---:|---:|
| Original L20 | 795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f | 193596 | 163 |
| L20-B supplement | 619051d20f1b7eb000e5ce7b5c3ae72f425b484eec9ac409e112eeae0745148c | 261427 | 15 |

## Results

**8/8 matrix cells passed, zero observed failures.** Exact original
verifier receipt SHA-256 is
`ff31299a401ee8ca867353b73065a0e7290f31081525f908ff15c9d3d53799f6`
across all cells and the embedded original VERIFICATION.json. Exact
supplement verifier receipt SHA-256 is
`99d9d96e5d4cf82ff072817172b9161c965c7d1fb0aacb1c6218d725b7b682c6`
across all cells and preserved replay.expected.json.

Matrix: Debian GNU/Linux 13 (trixie), Linux 6.18.64 x86_64, preinstalled
CPython 3.12.16 and 3.13.5, each in four environment cells:
LC_ALL=C vs C.UTF-8 and TZ=UTC vs America/Chicago. LANGUAGE not set;
LANG equals LC_ALL. PATH=/usr/bin:/bin; only the four explicitly
listed environment variables are passed. Actual probes record Python
version/build/executable, OS, initial/configured locale, preferred and
filesystem encoding, stdout encoding, UTF-8 mode, TZ names and fixed
January/July epoch local representations. C had initial C ctype and
Python UTF-8 mode 1, C.UTF-8 ctype and UTF-8 mode 0. UTC versus
Chicago CST/CDT and corresponding fixed winter/summer local times
confirmed. C is **not** a claim of ASCII-only Python I/O.

| Literal replay | Per cell | Repeated 8-cell runs |
|---|---:|---:|
| Original L20 verifier (includes L20 regression) | 230 test methods, 21 exact CLI fixtures | 1840 methods, 168 fixtures |
| L20-B verifier, its own stripped component environment | 58 methods, 6 exact CLI fixtures | 464 methods, 48 fixtures |
| L20-B verifier regression suite | 4 methods | 32 methods |
| Additional direct six-pack B replay with matrix LC/TZ inherited | 58 methods, 6 exact CLI fixtures | 464 methods, 48 fixtures |

**2,800 repeated successful method executions and 264 repeated exact CLI
fixture executions**, not 2,800 unique tests or 264 unique fixtures.
The original 230 + supplemental 58 + supplemental-verifier 4 method
counts are from listed source suites; 27 distinct fixture comparisons
are repeated (21 original + six supplement). Direct B replays repeat
the six supplemental packs, not new components. 48/48 direct suites and
48/48 fixture comparisons passed. All eight original and all eight
supplement receipts matched exact preserved bytes, not merely parsed JSON.

### Why direct B replay was necessary

Original L20 verifier propagates caller environment to its fixed children.
L20-B deliberately strips LC_ALL, LANG and TZ before executing its
six source archives, retaining a minimal PATH/system/temp subset.
On this Linux host the separate fallback probe under PATH-only child
environment had initial C.UTF-8 ctype, UTF-8 mode 1 and CST/CDT,
regardless of the outer matrix cell. Therefore the original
L20-B verifier pass is **not** itself evidence that its components ran
under each requested locale/timezone. The additional direct replay
extracts each of the same six exact pinned inner archives separately,
under the actual matrix LC/TZ, and runs the same literal reviewed test
module and CLI fixture command pair. Direct CLI stdout matches each
preserved output SHA and corresponding L20-B receipt. No product edits
or arbitrary dispatch.

## Reproduce

From a new evidence directory:

```sh
sha256sum -c SHA256SUMS
python3 -I -B verify_evidence.py | cmp - evidence.expected.json
python3 -B run_matrix.py /path/to/exact-L20.zip /path/to/exact-L20-B.zip new-matrix
```

The last command requires the same two preinstalled Linux interpreters
(no installs):

- /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12
- /usr/bin/python3.13

It verifies both archives' exact SHA/size/member count, regular member
types, safe literal paths, duplicates/case-fold collisions, CRC and
expanded-size bounds before extraction/execution. Each of eight cells
has fresh outer original + supplement extraction, checked member
readback and supplemental SHA256SUMS verification. Each direct B
component has a separate fresh exact-hash inner extraction. The
original literal launch is `python -I -B portable_lattice/l20/verify.py`;
supplement `python -I -B verify_supplement.py`, regression
`python -B -m unittest -v test_followup`; inner direct pairs are fixed,
compiled in run_matrix.py. Input paths are only accepted after exact
verified archive identity. No commands from data or manifest dispatch.

matrix/matrix.json contains runtime probes, exact receipt comparisons,
actual method counts, each direct pair's test transcript and CLI digest,
and aggregate counts. Sixteen separate stdout JSON receipts preserve
the exact original/B verifier outputs. Test transcripts contain actual
runtime timing, not claimed byte-reproducible across re-execution.
verify_evidence.py independently reads recorded matrix artifacts,
recomputes receipt hashes, checks environment probes, counts and direct
CLI equality against B component receipts, and emits deterministic
structure-only evidence verification. It does not rerun source archives.

### Scope and limitations

This proves the tested fixed synthetic source archives ran under the
specified Linux/Python/environment conditions. No hardware or Windows
coverage, macOS/Android/iOS runtime, Python version outside these two,
source-level cross-language parity, deployed route, native installation,
live provider, registry, or actual user's dataset coverage is claimed.
Do not equate archive verification with authenticity or deployment.
Original code and archives unchanged, no network, installs, spending,
external calls, or live data. Next: shared integration lead independently
read back exact evidence and choose whether to integrate.
