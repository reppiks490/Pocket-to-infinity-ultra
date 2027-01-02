# Pocket to Infinity · Lattice cumulative-v2 (L20-I)

One portable source capsule preserves 25 exact immutable archive inputs and all nested source/evidence bytes: 54 recursively checked ZIP nodes. It carries previous L20-E cumulative source, four additional evidence archives, and 20 fourth-cycle source packs. It does not rewrite older files, install software, activate tools, deploy, or claim browser/native-device/production proof.

## Use immediately

1. Confirm the outer release SHA-256 through its trusted publication receipt; extract with a trusted ZIP reader into an empty directory.
2. Enter `portable_lattice/l20/cumulative-v2/`.
3. Use preinstalled Python 3.12.16 and Node 24.24.0 (actual Linux replay runtime; other runtime versions are not qualified by this capsule). No installs, providers, network, private data, or credentials required.

```sh
sha256sum -c SHA256SUMS
python3 -B -m unittest -v test_capsule
python3 -I -B verify_receipt.py | cmp - evidence.expected.json
python3 -I -B verify_capsule.py > replay.actual.json
cmp replay.actual.json replay.expected.json
```

The fixed verifier accepts no runtime arguments, shell commands, manifest commands, custom operation names or user code. It checks each exact original archive SHA-256/size and every recursive member's hash, CRC, path/type, collision and bounded expansion before executing any reviewed entrypoint. Each approved suite runs in a separate fresh extraction, never a joined tree. Node/Python fixed command list is literal in verify_capsule.py. Exact immutable GitHub refs and prior source SHA-256s are preserved in SOURCE_MANIFEST.json; REMOTE_READBACK.json independently checks the 25 Git blob identities and bytes. Archive digest pins are integrity checks, not cryptographic signatures: validate the release digest before trusting this verifier.

## Capability and use map

| Archive group | What to extract and use |
|---|---|
| L20-E prior cumulative | Original L01–L19 and E01 combined tools; E02–E06 supplemental pipelines and L15-B independent witness; 19 third-cycle lane improvements and exact older C/D evidence. Extract its nested archive, follow its own README or choose individual nested source ZIP. |
| L03-C / L04-C / L06-C | Independent JS grid coverage, visibility timeline, stratified missingness |
| E07 / E08 / E09 | Fixed replay custody, revision-time pipeline, two-stage typed crosswalk → unchanged-child FK impact |
| L08-C / L09-C / L09-D | JS crosswalk composition, JS capacity audit, variable-capacity ledger |
| L10-C / E10 | JS survey eligibility bounds, two-wave bounds |
| L11-C / L12-C | JS weighted group stability and balanced cohort intersection |
| E11 / L14-C / L15-D | Chunk receipt dictionary delta, JS inert transport recovery, JS wildcard JSON shapes |
| L16-C / L17-C / L18-C | JS JSONL quarantine, declared lineage reachability, interval bounds |
| E12 | Variable-capacity accessible report |
| L20-F/G/H, L01-C | Preserved additional evidence. These are not newly executed source packs in this capsule. |

To use an individual tool: locate its exact source ZIP in `archives/` (or inside L20-E for prior cycles), verify that archive's SHA-256 against the source manifest, extract it into a separate empty folder, follow its original README and exact example. Python and JavaScript tools are ordinary fixed stdin CLIs or importable modules, not a dynamically dispatched toolbox. The capsule verifier never executes caller-supplied code or inputs. Original source ZIP bytes are preserved, not replaced by the new capsule.

## Replay accounting and limitations

Previous L20-E actual acceptance: 485 existing methods +7 E verifier methods =492 previous exact methods, 49 fixed CLI fixtures. Fourth-cycle: 20 existing suites, 147 methods and 21 fixed CLI fixtures. Cumulative **639 distinct existing methods, 70 fixed exact CLI fixtures**. Eight new L20-I verifier regression methods are separate. L11-C and L17-C literal parity witnesses re-execute another 160 and 171 actual Node CLI cases (331 total) with exact independent parity receipt comparison; their cases are **not** counted as extra unittest methods or fixed fixtures. Other generated subcases inside methods are not inflated. Fresh replay repeats tests; not new unique tests.

F joined-tree evidence and G earlier portability matrix are carried intact but not reexecuted or generalized to the fourth-cycle tools. H is explicitly **BLOCKED**: Chromium browser imports, fixture comparisons, screenshots and viewport checks were not run; static/Node work is not browser proof. L01-C native CLI evidence is integrity-preserved only; its reviewed native source tree is separate and requires authorized exact source access before replay, not embedded activation. No current joined-tree certification, browser/OS-device installation, source data coverage, live service, spending, training or deployment inference. Use only safe synthetic or authorized inputs in each component.

Base a95d82db1019157b0c17f49c13caba6b03be8b21; #150 prior head a1bb517f02ef7766727a8298de5f7a2359766dc6; claim #1 comment 8245510469. Recursive archive identity, file index and expanded sizes in SOURCE_MANIFEST; exact replay evidence in replay.expected.json.
