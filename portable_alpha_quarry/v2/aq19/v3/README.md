# AQ19-V3-A: independent same-host AQ03 custody fault audit

Fixed **Linux-only** synthetic fault containment and measured resource-budget harness for existing exact AQ03 V3 split-custody candidate (#91 commit `235473a5458e5960445a6009bc150f129d7c8d2d`). Candidate files are exact reviewed copies solely to reproduce this audit, not new AQ03 source credit:
- `candidate/split_custody.py`: SHA-256 a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5
- `candidate/pinned_csvqa.py`: SHA-256 2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14

The harness verifies exact reviewed source pins before executing a fixed, local candidate child. Runs only in isolated local temp files with synthetically generated CSV streams. User cannot supply code, target, PID, resource limits or input data. Caller can choose only a bounded generated row count 1..100,000 per part and repeat count 1..3. No network, installs, credentials, production services, arbitrary commands, provider calls, live trading, disk mutations of candidate sources, or shared process interference. No cross-runtime or Windows/macOS performance claims. Use a read-only trusted checkout into scratch, not a hostile filesystem (source pins are integrity checks, not sandbox security guarantees).

## Run
```sh
python3 -I -B test_fault_audit.py -v
python3 -I -B fault_audit.py --rows-per-part 100000 --repeats 2 > replay.json
```
The four test methods perform 30 fixed AQ03 subprocess invocations across the small suites; out-of-range argument and source-pin mismatch preliminary refusals launch no candidate child. The full recorded benchmark is a separate 20 fresh candidate invocations: ten fixed cases, two repeats each, a synthetic 300,000-row valid case and late-failure cases that scan most/all of that input before refusal.

## Cases and independent oracle
- Valid 3-part control: exactly 300,000 rows and numeric cells, exact byte sum, SHA-256 each raw part; exact aggregate counts independently derived from generated integer sequence.
- Truncated/tampered final part: first two accepted parts preserved, final held; independently verified consumed raw count/digest and same-length modified digest. No aggregate.
- Late invalid UTF-8 / overlong physical line: final frame has correct declared raw identity but logical parse refusal; independently asserted last-part reason, first two accepted, aggregate withheld.
- Oversize individual/total declaration: synthetic manifest exceeds 32 MiB part / 256 MiB total declaration, respectively, without allocating those payloads. Refused before any accepted parts. Not a real large payload test.
- Missing/reordered last ordinal: first two accepted; no aggregate.
- Trailing bytes: independently verifies all three accepted raw parts while whole-input sequence remains incomplete; no aggregate.
Each case checks exact expected exit and reason, actual accepted count, part ordinal, raw and logical counts/hash identity, fail-closed `joined:null` on all nine invalid cases, deterministic response SHA across repeats. No claim of recovery, source authenticity or absent rows.

## Resource containment and limits
Fixed child wall deadline 15 s (monotonic polling; if breached, SIGKILL **only the owned direct child** then reap), 10 s Linux CPU limit, 128 MiB virtual-address-space limit, 1 MiB per output file limit and 8 MiB harness-generated input cap. Only fixed reviewed child executes, no descendants created by its source. Every child observed through Linux wait4; peak RSS is reported in KiB, not virtual memory; it can include startup/fork inherited high-water. Wall latency includes process creation, parsing, hashing, polling (5 ms interval), and reaping, excludes synthetic producer and temp-input setup. CPU child user+system time measured separately. Readback capped; no stderr expected. No timeout occurred in reported successful trials, so deadline interruption path is implemented but **not exercised** by this evidence. These budgets are harness bounds on one host/profile, not guarantees for arbitrary inputs. Oversize manifests do not establish behavior near actual payload-size maximum. Resource limits are not a security sandbox.
Recorded full run: Linux x86_64 Python 3.12.16, 20 actual child runs (2 valid +18 fail-closed), all successful expected exits, no timeout, per-case identical response hashes. Median measured valid 3523.912 ms; late truncation 3379.447 ms; tamper 3516.087 ms; late UTF-8 2841.148 ms; late line limit 3036.356 ms; oversize manifest part/total 96.129/99.213 ms; missing/reordered 2081.340/2189.810 ms; trailing 3037.434 ms. Maximum OS child RSS 59,824 KiB, producer excluded except startup/fork effects. Measurements reflect observed concurrent host, not speedups; comparisons use valid control in same run, not previous million-row AQ03 workload. Replay should verify input/response hashes, expected exits/counts and new measured resource values; latency/RSS need not be identical.

All original AQ19/AQ03 work preserved, synthetic-only evidence; no activation, deployment or registry integration.
