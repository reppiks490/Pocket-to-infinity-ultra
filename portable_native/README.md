# Reviewed native exchange kit

This source-only component recovers 68 previously reviewed deterministic W82 native document, education, caption, and interchange operations into the ULTRA Git repository. No new capability count is claimed until reconciliation with the existing web/offline inventories. It is separate from the large external archive and the historical 1,954 figure. The component uses only Python's standard library. No package installation, key, network access, or VM-specific file is required.

From a trusted checkout:

- `python3 -I -B portable_native/native_exchange.py list` discovers 68 typed names.
- `python3 -I -B portable_native/native_exchange.py call exchange.matrix_market` accepts the operation's JSON arguments on standard input, for example `{"matrix":[[0,2],[3,0]]}`.
- `python3 -I -B portable_native/native_exchange.py mcp` starts the fixed, local JSON-RPC stdio endpoint for a compatible authorized MCP host. It cannot invoke an arbitrary command or connect to an external provider. Discovery never executes a route.
- `python3 -I -B portable_native/verify_native_exchange.py` reproduces the fresh-process verification of all 68 entries plus independent artifact generation and readback, 94 successful calls and 142 refusals. It tests only supplied synthetic examples and invalid input; it does not certify the full original archive or hosted integrations.

Exact reviewed W82 archive digest and original member provenance are in `SOURCE_PROVENANCE.json`. Only the fixed first-party implementation subset is included. A minimal compatible canonical JSON/input contract replaces the dependency on the broad Pocket executor. The original source remains unchanged. No credentials, provider bindings, private access links, or other downloaded code are included. No external package has been installed or automatically activated.
