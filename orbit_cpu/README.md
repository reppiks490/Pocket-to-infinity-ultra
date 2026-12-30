# Optional local language host

This directory contains a first-party Python and NumPy reader and CPU engine for a single, fixed set of numeric model data. The ordinary local guide and checked numeric answer work without NumPy, the tokenizer, any model or a provider. No checkpoint is activated automatically.

The optional data are the four unmodified files enumerated by `assets.py` from [Hugging Face / SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac), published by Hugging Face under [Apache License 2.0](LICENSE-Apache-2.0.txt). This copy of the license applies to those data. All four files retain their original bytes. No custom source, template engine, hosted API, third-party model loader or pickle is required. Hugging Face and the upstream contributors retain their rights. No endorsement is implied.

See `scripts/fetch_cpu_data.py` for verification and optional, explicitly requested download. Keep the data outside the repository on a trusted local filesystem. `scripts/cpu_assist.py` is the user-facing client. A short question is not authorization to execute a task. The model is allowed to produce text, never a call, plan, approval or selected path.
