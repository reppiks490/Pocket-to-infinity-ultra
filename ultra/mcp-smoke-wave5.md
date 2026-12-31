# MCP smoke wave4+5 (2026-12-31)

Da approved 'Keep going' 2026-12-31 00:01 CT on the exact sandboxed offline MCP initialize/tools-list question (wave5 STATIC_ONLY 16 + wave4 mcpo/dembrandt/ghidramcp/mobile-mcp). Isolated venv on home disk / node --ignore-scripts, wheel-only pip, scrubbed env no API keys, smokes in run-sandboxed (no network), no real service calls. Downloaded trees inspected and copied to activated/<slug>/app, never run in place (drawio: published 2.6.1 npm tarball, integrity-verified, same version as tree package, pnpm workspace build not forced).

**PASS 12 / FAIL 8 of 20. Flipped 12 PASS-only to invocable_now; invocable (invocable_now* + public_api_no_key) 1333 -> 1345; registry rows 17629 unchanged in txn; backup ultra/catalog-pre-mcp-smoke-wave5-backup.sqlite (local). Protected/not overwritten: none (all 20 were quarantined, none skill-text).**

## PASS (flipped, pocket.py invoke <idx> --run)

- 16411 LaurieWired/GhidraMCP -> activated/ghidra-mcp — PASS LaurieWired/GhidraMCP serverInfo {'name': 'ghidra-mcp', 'version': '1.30.0'} protocol 2025-03-26 tools 30 ['get_program_info', 'list_functions', 'list_methods', 'search_functions_by_name', 'list_classes', 'list_namespaces', 'list_segments', 'list_imports'
  Qualification: initialize/tools-list offline; tools need running Ghidra + extension bridge (or headless pyghidra + GHIDRA_INSTALL_DIR), not connected in smoke
- 16412 mobile-next/mobile-mcp -> activated/mobile-mcp — PASS mobile-next/mobile-mcp serverInfo {'name': 'mobile-mcp', 'version': '0.0.1'} protocol 2025-03-26 tools 37 ['get_more_tools', 'mobile_list_available_devices', 'mobile_login_to_cloud_provider', 'mobile_list_remote_devices', 'mobile_allocate_remote_device', 
  Qualification: initialize/tools-list offline; tools need Android/iOS device, emulator or cloud device, not connected in smoke
- 16429 open-webui/mcpo -> activated/mcpo — PASS open-webui/mcpo proxy OpenAPI paths ['/pocket_add'] QUALIFICATION: MCP-to-OpenAPI proxy verified offline against a synthetic downstream MCP server (pocket_add); real use needs a downstream MCP server command; MCPO_API_KEY optional, none used
  Qualification: MCP-to-OpenAPI proxy verified offline against a synthetic downstream MCP server (pocket_add); real use needs a downstream MCP server command; MCPO_API_KEY optional, none used
- 16430 dembrandt/dembrandt -> activated/dembrandt-mcp — PASS dembrandt/dembrandt serverInfo {'name': 'dembrandt', 'version': '0.50.0'} protocol 2025-03-26 tools 23 ['get_design_tokens', 'get_color_palette', 'get_typography', 'get_component_styles', 'get_surfaces', 'get_spacing', 'get_motion', 'get_brand_identity', 
  Qualification: initialize/tools-list offline; extraction tools drive a browser via playwright-core at call time, not called in smoke
- 16473 nickclyde/duckduckgo-mcp-server -> activated/duckduckgo-mcp-server — PASS nickclyde/duckduckgo-mcp-server serverInfo {'name': 'ddg-search', 'version': ''} protocol 2025-03-26 tools 3 ['search', 'fetch_content', 'expand_link'] QUALIFICATION: initialize/tools-list offline; search/fetch tools call DuckDuckGo/web at tool-call time 
  Qualification: initialize/tools-list offline; search/fetch tools call DuckDuckGo/web at tool-call time (no key), not called in smoke
- 16475 akfamily/aktools -> activated/aktools-mcp — PASS akfamily/aktools serverInfo {'name': 'AKTools', 'version': '0.1.15', 'websiteUrl': 'https://aktools.akfamily.xyz/'} protocol 2025-03-26 tools 4 ['search_interfaces', 'describe_interface', 'get_data', 'save_data'] QUALIFICATION: initialize/tools-list offli
  Qualification: initialize/tools-list offline; get_data tool fetches AKShare financial data over network at call time (no key), not called in smoke
- 16476 robotmcp/ros-mcp-server -> activated/ros-mcp-server — PASS robotmcp/ros-mcp-server serverInfo {'name': 'ros-mcp-server', 'version': '2.14.7'} protocol 2025-03-26 tools 31 ['get_actions', 'get_action_details', 'get_action_status', 'send_action_goal', 'cancel_action_goal', 'connect_to_robot', 'ping_robots', 'get_ve
  Qualification: initialize/tools-list offline; tools need a ROS rosbridge websocket (default 127.0.0.1:9090), not connected in smoke
- 16478 TensorBlock/awesome-mcp-servers -> activated/awesome-mcp-registry — PASS TensorBlock/awesome-mcp-servers serverInfo {'name': 'tensorblock-mcp-registry', 'version': '0.1.0'} protocol 2025-03-26 tools 3 ['search_servers', 'get_server_profile', 'get_install_config'] QUALIFICATION: registry MCP server over locally built catalog.js
  Qualification: registry MCP server over locally built catalog.json from downloaded profiles; initialize/tools-list offline, search tool is local-catalog only
- 16479 lgazo/drawio-mcp-server -> activated/drawio-mcp-server — PASS lgazo/drawio-mcp-server serverInfo {'name': 'drawio-mcp-server', 'version': '2.6.1'} protocol 2025-03-26 tools 31 ['get-selected-cell', 'add-rectangle', 'add-edge', 'delete-cell-by-id', 'get-shape-categories', 'get-shapes-in-category', 'get-shape-by-name'
  Qualification: initialize/tools-list offline from published drawio-mcp-server@2.6.1 npm tarball (integrity-verified, same version as downloaded tree package); diagram tools local
- 16481 regenrek/deepwiki-mcp -> activated/deepwiki-mcp — PASS regenrek/deepwiki-mcp serverInfo {'name': 'my-mcp-server', 'version': '0.0.12'} protocol 2025-03-26 tools 1 ['deepwiki_fetch'] QUALIFICATION: initialize/tools-list offline via tsx; deepwiki tool fetches DeepWiki over network at call time (no key), not cal
  Qualification: initialize/tools-list offline via tsx; deepwiki tool fetches DeepWiki over network at call time (no key), not called in smoke
- 16484 diivi/aseprite-mcp -> activated/aseprite-mcp — PASS diivi/aseprite-mcp serverInfo {'name': 'aseprite', 'version': '1.30.0'} protocol 2025-03-26 tools 145 ['create_canvas', 'add_layer', 'add_group', 'add_frame', 'set_frame', 'set_frame_duration', 'set_layer', 'draw_pixels', 'draw_line', 'draw_rectangle', 'f
  Qualification: initialize/tools-list offline on host Python 3.12 (pyproject requires >=3.13); drawing tools need Aseprite binary, not called in smoke
- 16486 rootSunc/CNEquity -> activated/cnequity-mcp — PRE ['/home/hatch/workspace/pocket-to-infinity/activated/cnequity-mcp/venv/bin/python', '-m', 'cnequity', 'config', 'create'] rc 0 Written to /tmp/pocket-smoke-home/.config/cnequity/config.toml | It extends the built-in defaults and sets only data.root (an abs
  Qualification: initialize/tools-list offline; smoke uses config-create pre-step + mcp --live (no lake; empty-lake guard otherwise); tools query local lake or live source at call time; snownlp omitted (no wheel, sentiment-only dep)

## FAIL (not flipped, verdict noted in registry blocker/vet_flags)

- 16474 MiniMax-AI/MiniMax-MCP [smoke_sandboxed_offline] — unpy>", line 198, in _run_module_as_main\n  File "<frozen runpy>", line 88, in _run_code\n  File "/home/hatch/workspace/pocket-to-infinity/activated/minimax-mcp/app/minimax_mcp/server.py", line 42, in <module>\n    raise ValueError("MINIMAX_API_KEY environment variable is required")\nValueError: MINIMAX_API_KEY environment variable is required\n') 
- 16485 krakenfx/kraken-cli [static_no_toolchain_trading] — Rust workspace (rust-version 1.97), no cargo toolchain on host; kraken-mcp is a trading front-end, live paths credential-gated. Not built.
- 16492 metoro-io/mcp-golang [static_no_server_no_toolchain] — Go MCP library/SDK, not a standalone server; no Go toolchain on host.
- 16493 atlassian/atlassian-mcp-server [static_remote_only] — Config/skills package only: mcp.json points at remote https://mcp.atlassian.com/v2/mcp (Atlassian OAuth/network). No local server code to smoke; skill text protected, not flipped.
- 17628 tensorpass/aiconnect [static_remote_only] — No local MCP server in tree: mcp-registry entries are remote streamable-http (tensorpass.app/mcp docs, plan.tensorpass.app/mcp account OAuth); packages are UI SDK (engines node>=26, host 24).
- 17630 Belluxx/sharp-search [smoke_sandboxed_offline] — "/usr/lib/python3.12/subprocess.py", line 1026, in __init__\n    self._execute_child(args, executable, preexec_fn, close_fds,\n  File "/usr/lib/python3.12/subprocess.py", line 1955, in _execute_child\n    raise child_exception_type(errno_num, err_msg, err_filename)\nFileNotFoundError: [Errno 2] No such file or directory: \'/usr/local/searxng\'\n') 
- 17633 modelcontextprotocol/go-sdk [static_no_server_no_toolchain] — Official Go SDK, not a standalone MCP server; no Go toolchain on host (go.mod requires go 1.26). Library for building servers.
- 17635 modelcontextprotocol/csharp-sdk [static_no_server_no_toolchain] — Official C# SDK, not a standalone MCP server; no dotnet toolchain on host.

## Verification

- pocket.py invoke --run samples PASS rc0: 16411 GhidraMCP (30 tools), 16412 mobile-mcp (37), 16429 mcpo (proxy OpenAPI /pocket_add), 16486 CNEquity, 16478 awesome-mcp-servers registry (3).
- Refusals rc3 verified: 16474 MiniMax-MCP, 16493 atlassian (quarantined, exact blocker returned).
- Detail: ultra/mcp-smoke-wave5-results.json; harness ultra/mcp_smoke_wave5.py; flip ultra/flip_registry_mcp_smoke_wave5.py; flip result ultra/mcp-smoke-wave5-flip-result.json.
