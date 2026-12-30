# A real CPU host, with a separately checked answer

Pocket can now serve as a local calculation partner to a small model. A host proposes a question, supplies its typed inputs and chooses the field it expects. Pocket selects a calculation, returns a reviewable plan, runs only after approval and retrieves the requested number from the checked result. Model text is optional. A wrong or missing completion does not replace the number.

This experiment uses [SmolLM2 135M Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac), a small open-weight language model. No subscription, GPU, hosted generation service or provider credentials were used. The language client, tokenizer, inference path, four new MCP controls and these experiments do not increase the calculation count.

## Use the client

From the source folder on a POSIX host with Python 3.11+ run

```sh
python3 -IBS scripts/cpu_assist.py < examples/orbit-checked-choice.json
```

Review the returned operations and the task, arguments and output path in that JSON file. Reuse its exact `review_sha256` on the identical input. The following call only requires Python for this choice task.

```sh
python3 -IBS scripts/cpu_assist.py --approve REVIEWED_DIGEST < examples/orbit-checked-choice.json
```

The answer is 3. The returned evidence includes the path, result SHA-256, selected value SHA-256 and plan digest. The [guide](ORBIT-GUIDE.md) explains how to inspect the larger result and validate checks through a longer-lived MCP session. The CLI closes its temporary server after each invocation. Duplicate suppression applies within a session.

To add a language response, use an existing NumPy installation and an absolute, real model directory outside this checkout. On the tested machine, limiting BLAS parallelism made short CPU generation practical. With the private full ZIP extracted, work from `Pocket/ULTRA/source` and set `MODEL_DIR="$(cd ../../Optional/model && pwd -P)"`. With the public source package choose the model folder from the optional CPU kit. Use `-IB` when NumPy is needed and `-IBS` for the model-free path.

```sh
export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2
python3 -IBS scripts/fetch_cpu_data.py "$MODEL_DIR"
python3 -IB scripts/cpu_assist.py --model-directory "$MODEL_DIR" --direct --tokens 96 < examples/orbit-checked-choice.json
python3 -IB scripts/cpu_assist.py --model-directory "$MODEL_DIR" --approve REVIEWED_DIGEST --tokens 96 < examples/orbit-checked-choice.json
```

`--decimal-only` restricts the optional model to a signed base-ten number without exponents. It can still choose an incorrect number. If no verified model is available for a reviewed calculation, the checked answer remains usable. A direct model request requires the optional runtime and data.

## What changed in the 60 paired tasks?

These are **60 distinct, fixed synthetic questions**, rerun under different conditions. Repetitions are never counted as additional tasks or tools. A trial is successful only if the completion contains exactly one numeric occurrence and that number equals the independent decimal answer. Explanations containing several numbers, including correct workings, fail that rule. The decimal-only trial gives both model arms the same output grammar, removing that source of scoring ambiguity. The model is never given a reference answer.

| Run | Text alone correct | Text with checked value correct | Checked calculation correct | Median milliseconds, alone / assisted / calculation |
| --- | ---: | ---: | ---: | --- |
| [First run, 12 tokens](receipts/t318-cpu-first-run.json) | 0 | 7 | 54 | 842.9 / 1,109.0 / 174.9 |
| [Updated selection, 12 tokens](receipts/t318-cpu-reviewed-12.json) | 0 | 7 | 60 | 851.2 / 1,189.9 / 193.1 |
| [Updated selection, 96 tokens](receipts/t318-cpu-reviewed-96.json) | 0 | 27 | 60 | 1,603.7 / 1,597.7 / 187.5 |
| [Decimal-only, 12 tokens](receipts/t318-cpu-decimal.json) | 1 | 21 | 60 | 569.9 / 952.5 / 178.5 |

In the first run the planner asked for a choice on six minimax questions. The short operation had all its required inputs, while the longer analysis also needed counts for a separate experiment. The updated ranker favors an applicable complete contract in that situation. This adjustment was made **after seeing those results**. The same questions were used to test the fix. The improved score is a regression result on a known suite. Independent held-out questions would be needed to estimate generalization.

| Updated selection | Completed with one number | Correct | Wrong number | No single number | Failure rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| 96 tokens alone | 15 | 0 | 15 | 45 | 100% |
| 96 tokens assisted | 33 | 27 | 6 | 27 | 55% |
| Decimal alone | 60 | 1 | 59 | 0 | 98.3% |
| Decimal assisted | 60 | 21 | 39 | 0 | 65% |
| Checked field | 60 | 60 | 0 | 0 | 0% |

At 96 tokens, 19 direct and 13 assisted outputs hit the length limit. In the decimal run 17 direct and 24 assisted outputs reached the cap. In that run seeing the value improved 21 questions and broke one, `graph-2`. The model changed the correct answer 1 to 1.1000000000. The client therefore presents the checked field even when the explanation disagrees. Separate timing on the same machine includes guide review, approval revalidation, computation, selection and any model generation. No paid calls were made. RAM, CPU, energy and hardware were not priced. Individual wall-clock samples are affected by other activity on the host.

The [fixture](../examples/orbit-cpu-benchmark.json) covers combinations, integer bases, inches to millimeters, reading time, business days, absolute forecast error, minimax regret, graph cycles, grouped CSV sums and peak simultaneous cases. The [generator](../tests/cpu_tasks.py) uses independent standard-library arithmetic and enumeration. There are six examples per family. Each assisted run receives typed fields and an output path as additional information. It ranks candidates before comparing its selection with the predeclared allowed operation. No expected route is supplied to the ranker. A mismatch counts as a failure. The model sees just the question, answer instruction and, when assisted, the computed scalar. This design measures how well a model reproduces a computed fact and whether the fixed client can retrieve it. It does not show that the model can extract arbitrary structured inputs, pick paths or generalize to unrestricted work.

## Audit without a model

```sh
python3 -IBS scripts/orbit_benchmark_report.py --check
python3 -IBS scripts/orbit_benchmark_report.py > Pocket-Trials.html
python3 -IBS tests/test_cpu_host.py
python3 -IBS tests/check_guided_mcp.py
python3 -IB tests/check_cpu_report.py
```

The [offline report test](receipts/t318-cpu-report.json) uses existing Chromium and Playwright. It checks the recorded totals, filters, malicious changes to seven fields and layout at 320, 390 and 1,280 pixels. The report opens locally, contains all four trials and loads no remote resources.

## Obtain and verify the optional model

The [Apache-2.0 kit](https://github.com/reppiks490/Pocket-to-infinity-ultra/tree/81c0e562c98a437bb459d9158b13ea02b31c2c11/orbit_delivery/cpu-12fd25f77366) has nine numbered parts and a [manifest](receipts/t318-cpu-data.json). Its standard ZIP is 271,182,499 bytes. Assemble offline with a new absolute destination, outside Git.

```sh
python3 -IBS scripts/cpu_bundle.py join /absolute/parts-folder /absolute/new-folder --extract
python3 -IBS tests/check_cpu_distribution.py /absolute/parts-folder
```

If preferred, `python3 -IBS scripts/fetch_cpu_data.py /absolute/new-model-folder --fetch` explicitly requests the four public files over HTTPS from their pinned upstream revision. Without that flag the script only verifies an existing copy. Missing dependencies, inconsistent bytes, HTTP errors and rate limits stop retrieval. Interrupted downloads cannot replace an existing input. Never put model assets or credentials in the application source.

The [license and attribution](../orbit_cpu/README.md) cover the unmodified optional data. The Python host was written for this project. It reads a fixed 272-tensor layout with 134,515,008 BF16 parameters and uses NumPy FP32 arithmetic. It does not evaluate downloaded code or chat templates. The token budget is 1,024 including generated tokens. Each output is capped at 96 tokens. A fresh causal cache is constructed for each generation. The FP32 weights occupy about 538 MB and loading also requires temporary storage. Allow ample memory beyond the raw model size.

## Rerun inference and comparison

```sh
python3 -IB tests/check_cpu.py "$MODEL_DIR"
python3 -IB tests/benchmark_cpu.py "$MODEL_DIR" --run-reviewed-fixtures --tokens 12
python3 -IB tests/benchmark_cpu.py "$MODEL_DIR" --run-reviewed-fixtures --tokens 96
python3 -IB tests/benchmark_cpu.py "$MODEL_DIR" --run-reviewed-fixtures --tokens 12 --decimal-only
```

The initial selector is preserved at `512744f593c97726db446d0c38c4532998a417d7`. Its benchmark accepts the original default limit and `--run-reviewed-fixtures`. The later runs use the current selection code. This verification ran in a scrubbed environment with networking disabled using Linux user and network namespaces. Startup and token counts are in the receipts. Different BLAS implementations, hardware and near-tied logits may change the generated text.

The [CPU verification](receipts/t318-cpu-verification.json) checks 816 decoded tensor samples and compares a complete 49,152-logit vector with an independent double-precision implementation using complex rotations and explicit causal prefixes. The largest difference was about 0.000026. Both paths selected the same next token. It also checks three cache splits, restricted logits, ordinary and Unicode strings, malformed inputs, links and damaged files. This comparison uses the same pinned weights and tokenizer. It does not claim equivalence to every upstream tokenizer or inference runtime.
