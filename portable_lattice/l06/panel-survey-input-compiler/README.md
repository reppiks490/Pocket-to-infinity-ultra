# L06-V — fixed explicit panel/survey input compiler

Use the verified L06-U report workflow without hand-authoring any receipt
hashes. Provide literal synthetic leaf requests, explicit mappings,
policies and survey report claims. The compiler runs exactly sixteen
fixed direct original producer CLI calls; fills only the receipt envelope
hashes from real original stdout bytes; returns the actual complete U
anonymous report and a fixed digest-only stage ledger. No automatic
mapping, eligibility inference, claim correction, selection or report
acceptance. A valid mismatched survey report remains diagnostic.

## Input
One strict JSON object:
- quality: {before,after,stratum_pairs}, both literal original R quality
  requests {rows,columns,strata}, explicit S stratum-pair declarations.
- panel: {before,after,stratum_pairs}, both literal original N requests
  {roster,waves,selected_waves,records,strata,wave_contracts}, explicit
  panel O stratum-pair declarations.
- selected_wave_ordinal, pair_map, before_panel_links, after_panel_links,
  delivery_contract: exact original T ordinal mapping, links and contract.
- before_survey and after_survey: each {survey_request,analysis_request,
  ordinal_pairs,report}; literal SF {records}, MS {rows,columns}, actual
  original M caller bijection, literal original O survey report including
  claimed denominator/matrix/metric claims.
- before_survey_links, after_survey_links: complete original U explicit
  flat-row→analytic ordinal links. Typed full row equality independently
  checked by actual U. No inferred real-world pairing.

No caller receipt digest, executable, command, module/path or arbitrary
stage selection. Leaf rows can contain supplied field names, not a command
or execution instruction; all original data validation inherited. Four
synthetic worked input examples here are derived from exact published U
swap/residual/empty/typed fixtures by removing receipt envelopes and
renaming only the fixed compiler wrapper fields. Original rows/policies/
claims/pairs and exact typed values unchanged. MANUAL_REFERENCE binds
original fixture SHA and exact expected original U output and all sixteen
manual input/receipt digest pairs.

## Execution and result
Sequence: original R before, R after, S; original N before, N after,
panel regression O; T; original before SF, MS, M, survey O; original after
SF, MS, M, survey O; U. Actual stdout byte SHA including LF, historical
SF and MS output spaced sorted ASCII JSON (not compact re-encoding).
All other original outputs exact compact sorted ASCII JSON+LF,
schema/input digest and explicit upstream receipt bindings checked;
SF/MS do not emit their own input SHA, so separately compute canonical
input hash, verify exact schema/counts/format and rely on actual M/U
downstream independently revalidating original leaf receipts.
Repeated internal producer calls made by the original CLIs are not counted
as new direct compiler stages, and prior tests earn no new credit.

Thirteen immutable reviewed literal runtime source byte lengths/SHA
preflight before activation and held bytes privately staged; same exact
source buffers checked after execution. No caller-chosen invocation.
Final actual U request not emitted; only its canonical SHA, actual full
stdout SHA and the verified U report. Sixteen stage rows contain only
fixed stage name, canonical input SHA, actual stdout SHA and byte length.
No raw intermediate stdout, input rows, field labels, IDs, raw ordinal
maps, claims, error strings, or input envelope echo. Digests are not
privacy or authenticity proof; use synthetic non-sensitive examples.

Malformed input or source pins refuse static exit2/no stdout. Producer
failure produces a fixed COMPILER_STAGE_REFUSED and literal stage name,
never original stderr or partial result. Original U report flags retain
separate panel/survey denominators and known/unknown/unreceived/residual
evidence, no population, identity or unreceived quality inference.
Report mismatch remains visible; no change to claims or policy.

Caps: outer raw/canonical 10MiB+65536; per leaf <=1MiB, inherited S/O
panel<=2MiB+4096, T<=2*(2MiB+4096)+16384, M<=2MiB+4096, survey O
<=3MiB+4096, U<=T+2 O+32768; stage stdout and final<=1MiB.
Fixed per-stage deadlines60–1800s and overall3600s between source
staging and final producer. Strict UTF8/duplicate keys/nonfinite, safe
integer no integer -0, real lexical<=512. Actual inherited <=256
records/rows/roster, panel <=16 waves/4096 explicit records, bounded
strata/columns. Trusted local interpreter/OS/stdlib; not hostile sandbox.
No network, provider, live/private data, installs, arbitrary dispatch,
registry/native activation, merge, deployment or authorization.

Replay extracted root:
    P=portable_lattice/l06/panel-survey-input-compiler
    sha256sum -c "$P/SHA256SUMS"
    python3 -I -B "$P/test_compiler.py" -v
    for n in swap residual empty typed mismatched-report; do
      python3 -I -B "$P/compile_input.py" < "$P/$n.json" | cmp - "$P/$n.expected.json"
    done

Exact U #12417a3a83e01caf01462e00772c72a577e499c3877; immutable
per-path prior refs in SOURCE_PINS. Current main observed
6e46ccb9db9afa68a3a71c3e1ed27f818d502d28 and lead22dc8a88ddbe87d286c23e035bc44ec0f4c40681.
No external writes or upstream edits. Independent integration admission
remains separate.

Eight new distinct methods, five fixed exact outputs. All four published
manual U examples: every one of the sixteen original intermediate
canonical request and actual raw stdout digests exactly matches the new
compiled ledger, including spaced SF/MS leaf serialization; actual
U final raw stdout SHA exact. Wrong bool/int, signed-real-zero and
absent/null links reject at final reconciliation despite real computed
digests; wrong selected wave/member rejects at delivery. Well-formed
wrong survey report stays mismatched, other report unchanged. Actual
256-row two-column delivery, all thirteen changed/missing exact source
gates, extra digest/path/duplicate key/input cap, and sanitized fixed
SF/MS/O stage refusal controls. No repeated producer test credit.
