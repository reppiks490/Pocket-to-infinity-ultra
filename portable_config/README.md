# Local configuration and Python structure review

Five first-party data-only operations, Python 3.12 standard library. The fixed
CLI reads bounded JSON on stdin; no provider call, package installation, file
operation, code execution, or import of caller-provided source.

- code.python_outline: direct module and class declarations and imports with
  one-based line spans. Does not traverse conditional/nested function bodies,
  resolve imports, analyze behavior, or prove correctness. The AST is parsed,
  not executed.
- config.toml_decode: TOML 1.0 parse, finite bounded numeric values, explicit
  temporal tags; rejects caller-supplied reserved temporal tags. Not a writer.
- config.json_profile: exact node/type counts, top-level names/types, maximum
  depth, deterministic canonical JSON digest. JSON floats use normal Python
  floating-point semantics; this is not arbitrary-precision decimal arithmetic.
- config.schema_check: explicit structural types, properties, required,
  additionalProperties and array items only. No external references,
  coercion, regex, custom keywords or full JSON Schema compliance claim.
- config.patch_preview: add/remove object keys, replace/test exact object or
  array entries, with caller-supplied expected value for existing entries.
  Atomic in-memory result, no disk writes; root replacement and array
  insertion/removal deliberately unsupported. Canonical type-exact precondition
  compares distinguish false, 0 and 0.0.

Run the standalone or unified control:

    python -I -B portable_config/native_config.py list
    python -I -B portable_config/verify_config.py
    python -I -B portable_config/verify_config.py --unified
    python -I -B portable_config/verify_config_transport.py

The transport test uses the existing editable Word table tool and checks
actual report contents with python-docx. No local host installation or
hosted site change.
